import os, Mesh, Part, FreeCAD as App, FreeCADGui as Gui
# SM3-profile-based leg, v2. Trace the real SM3 femur(frame+cover)/tibia side
# silhouettes -> clean flat solid plates (one flat +/-Y face for the bed, fully
# solid for low-infill printing), then cut SG90-native closed pockets + spline
# bosses. Keep the SM3 foot. Scale 0.66.  (Old cantilever leg = build.py / KEEP)
OUT = r"C:/ultrafish/3dprint/sm3-sg90"
SM3 = r"C:\ultrafish\Arduino-Projects-main\Nova-SM3\STL Files\All Files"
S = 0.66
v = App.Vector
X, Y, Z, O = v(1, 0, 0), v(0, 1, 0), v(0, 0, 1), v(0, 0, 0)

def load(name):
    m = Mesh.Mesh(os.path.join(SM3, name + ".stl"))
    mat = App.Matrix(); mat.scale(S, S, S); m.transform(mat)
    return m

def _smooth(vals, w=1):
    n = len(vals)
    return [sum(vals[max(0, i - w):min(n, i + w + 1)]) /
            (min(n, i + w + 1) - max(0, i - w)) for i in range(n)]

def envelope(meshes, nbin=30, sm=1):
    """Project meshes along Y; per X-bin return (x, zbot, ztop) = side silhouette.
    Lightly smoothed (moving avg) to kill mesh/hole jaggies; cut clean pockets later."""
    bb = App.BoundBox()
    for m in meshes: bb.add(m.BoundBox)
    x0, x1 = bb.XMin, bb.XMax; span = (x1 - x0) or 1.0
    bins = {}
    for m in meshes:
        for p in m.Topology[0]:
            k = min(max(int((p.x - x0) / span * nbin), 0), nbin)
            lo, hi = bins.get(k, (1e9, -1e9)); bins[k] = (min(lo, p.z), max(hi, p.z))
    ks = [k for k in range(nbin + 1) if k in bins]
    xs = [x0 + (k + 0.5) * span / nbin for k in ks]
    zb = _smooth([bins[k][0] for k in ks], sm)
    zt = _smooth([bins[k][1] for k in ks], sm)
    return list(zip(xs, zb, zt))

def plate_from_env(pts, thick, ybase=0.0):
    """Closed XZ polygon (bottom L->R, top R->L) extruded +Y by thick."""
    bottom = [v(x, ybase, zb) for (x, zb, zt) in pts]
    top = [v(x, ybase, zt) for (x, zb, zt) in reversed(pts)]
    loop = bottom + top + [bottom[0]]
    f = Part.Face(Part.makePolygon(loop))
    return f.extrude(v(0, thick, 0))

def report(name, s):
    try:
        b = s.BoundBox
        print("  %-10s X=%6.1f Y=%5.1f Z=%6.1f vol=%8.0f solids=%d" %
              (name, b.XLength, b.YLength, b.ZLength, s.Volume, len(s.Solids)))
    except Exception as e:
        print("  %-10s ERR %s" % (name, e))

def main():
    fem_env = envelope([load("SM3_Frame_LeftFemur"), load("SM3_Cover_LeftFemur")])
    tib_env = envelope([load("SM3_Frame_LeftTibia")])
    T = 18.0
    femur = plate_from_env(fem_env, T)
    tibia = plate_from_env(tib_env, T)
    print("=== SM3-PROFILE PLATES (x0.66, %gmm thick, flat +/-Y face) ===" % T)
    report("femur", femur); report("tibia", tibia)

    nm = "sm3leg2"
    if nm in list(App.listDocuments()): App.closeDocument(nm)
    doc = App.newDocument(nm)
    tibia.translate(v(0, 40, 0))
    for n, sh, col in [("femur", femur, (0.6, 0.6, 0.65)), ("tibia", tibia, (0.3, 0.6, 0.9))]:
        o = doc.addObject("Part::Feature", n); o.Shape = sh
        o.ViewObject.ShapeColor = col
    doc.recompute()
    Gui.activeDocument().activeView().viewFront(); Gui.SendMsgToActiveView("ViewFit")

main()
