import os, Mesh, Part, FreeCAD as App, FreeCADGui as Gui
# SM3-profile leg v3b: clean clevis knee with a FEMUR FOLD-RECESS.
# Hinge at origin, axis Y. Femur extends -X (knee->hip), tibia extends +X (knee->foot).
# Femur (1 part) cradles the SG90 knee servo (output on hinge axis, +Y) AND is carved by
# the tibia's fold sweep so the centered shank nests in -> folds nearly flat, narrow knee.
# Tibia (1 part) = thin centered shank blade + 2-sided fork: +Y spline arm (driven, heat-set
# spline) and -Y idle hinge-peg arm, joined by a distal yoke wrapping the servo.
SM3 = r"C:\ultrafish\Arduino-Projects-main\Nova-SM3\STL Files\All Files"
S = 0.66; T = 18.0; SLOT = 6.0
v = App.Vector; X, Y, Z, O = v(1, 0, 0), v(0, 1, 0), v(0, 0, 1), v(0, 0, 0)

def load(name):
    m = Mesh.Mesh(os.path.join(SM3, name + ".stl")); mat = App.Matrix(); mat.scale(S, S, S)
    m.transform(mat); return m
def _sm(a, w=1):
    n = len(a)
    return [sum(a[max(0, i - w):min(n, i + w + 1)]) / (min(n, i + w + 1) - max(0, i - w)) for i in range(n)]
def envelope(meshes, nbin=30):
    bb = App.BoundBox()
    for m in meshes: bb.add(m.BoundBox)
    x0, x1 = bb.XMin, bb.XMax; span = (x1 - x0) or 1.0; bins = {}
    for m in meshes:
        for p in m.Topology[0]:
            k = min(max(int((p.x - x0) / span * nbin), 0), nbin)
            lo, hi = bins.get(k, (1e9, -1e9)); bins[k] = (min(lo, p.z), max(hi, p.z))
    ks = [k for k in range(nbin + 1) if k in bins]
    xs = [x0 + (k + 0.5) * span / nbin for k in ks]
    zb = _sm([bins[k][0] for k in ks]); zt = _sm([bins[k][1] for k in ks])
    return list(zip(xs, zb, zt))
def kneeZ(env, distal=True):
    e = sorted(env, key=lambda t: t[0], reverse=distal)[:3]
    return sum((zb + zt) / 2 for _, zb, zt in e) / len(e)
def plate(env, thick, dx, dz, y0):
    P = sorted((x + dx, zb + dz, zt + dz) for x, zb, zt in env)
    bot = [v(x, y0, zb) for x, zb, zt in P]; top = [v(x, y0, zt) for x, zb, zt in reversed(P)]
    return Part.Face(Part.makePolygon(bot + top + [bot[0]])).extrude(v(0, thick, 0))
def cyl(r, h, base, d=Y): return Part.makeCylinder(r, h, base, d)
def box(a, b, c, base): return Part.makeBox(a, b, c, base)
def rot(s, deg, ctr=O, ax=Y): s = s.copy(); s.rotate(ctr, ax, deg); return s

FENV = envelope([load("SM3_Frame_LeftFemur"), load("SM3_Cover_LeftFemur")])
TENV = envelope([load("SM3_Frame_LeftTibia")])
FDX, FDZ = -max(x for x, _, _ in FENV), -kneeZ(FENV, True)              # femur knee -> origin
TDX, TDZ = 8 - min(x for x, _, _ in TENV), -kneeZ(TENV, False)         # tibia shank starts X=8

def servo():
    return box(22.7, 22.5, 12.1, v(-16.7, -13.5, -6)).fuse(cyl(2.7, 4.5, v(0, 9, 0)))

def blade_sweep(fold):                 # thin centered shank blade only (for recess carve)
    return rot(plate(TENV, SLOT, TDX, TDZ, -SLOT / 2), fold)

def tibia_sweep(fold):                 # the body that sweeps into the femur (for display)
    shank = plate(TENV, SLOT, TDX, TDZ, -SLOT / 2)                     # centered thin blade, X>=8
    hubarm = box(9, 6, 12, v(0, 9, -6))                               # +Y arm  Y[9,15]  X[0,9]
    pegarm = box(9, 6, 12, v(0, -19, -6))                            # -Y arm  Y[-19,-13]
    yoke = box(5, 34, 14, v(8, -19, -7))                              # distal cross  Y[-19,15]
    return rot(shank.fuse(hubarm).fuse(pegarm).fuse(yoke).removeSplitter(), fold)

def tibia(fold=0.0):                   # full tibia: sweep + spline hub + idle peg (bored)
    hub = cyl(7, 6, v(0, 9, 0)).cut(cyl(2.5, 8, v(0, 8, 0)))          # +Y driven spline hub
    peg = cyl(6, 7, v(0, -19, 0)).cut(cyl(1.6, 9, v(0, -20, 0)))      # -Y idle peg hub
    return rot(tibia_sweep(0).fuse(hub).fuse(peg).removeSplitter(), fold)

def femur():
    sh = plate(FENV, T, FDX, FDZ, -T / 2)                            # shaft Y[-9,9]
    cradle = box(24, 22.5, T, v(-18, -13.5, -9))                     # holds servo, X[-18,6]
    cav = box(24, 24, 14, v(-17.5, -14, -7))                        # servo cavity, open +Y
    pegb = cyl(6, 7, v(0, -19, 0)).cut(cyl(1.7, 9, v(0, -20, 0)))    # -Y peg-hole boss
    fem = sh.fuse(cradle).cut(cav).fuse(pegb)
    # FOLD RECESS = a designed central slot: the tibia blade nests in here when folded.
    # Cut Y[-3,3] from Z=-3 up -> U-channel (bottom floor Z<-3 joins the two side rails = 1 solid).
    slot = box(122, SLOT + 0.6, 26, v(-114, -(SLOT + 0.6) / 2, -3))
    return fem.cut(slot).removeSplitter()

def peg(): return cyl(1.5, 30, v(0, -20, 0))

def report(n, s):
    try:
        b = s.BoundBox
        print("  %-12s X=%6.1f Y=%5.1f Z=%6.1f vol=%8.0f solids=%d" %
              (n, b.XLength, b.YLength, b.ZLength, s.Volume, len(s.Solids)))
    except Exception as e: print("  %-12s ERR %s" % (n, e))

def main():
    fem, sv, tib0 = femur(), servo(), tibia(0)
    print("=== CLEVIS LEG w/ FOLD-RECESS (SM3 x0.66, SG90) ===")
    report("femur", fem); report("tibia(0)", tib0); report("servo", sv)
    print("=== KNEE FOLD (tibia vs recessed femur) ===")
    for a in (0, 60, 90, 130, 150, 165):
        print("  fold %3d deg  interf=%8.1f mm^3" % (a, fem.common(tibia(-a)).Volume))

    nm = "sm3leg3"
    if nm in list(App.listDocuments()): App.closeDocument(nm)
    doc = App.newDocument(nm)
    foot = load("SM3_Foot"); fb = foot.BoundBox
    foot.translate((8 + (max(x for x, _, _ in TENV) - min(x for x, _, _ in TENV))) - (fb.XMin + fb.XLength / 2),
                   -(fb.YMin + fb.YLength / 2), TDZ - (fb.ZMin + fb.ZLength / 2))
    for n, s, c in [("femur", fem, (0.55, 0.6, 0.55)), ("servo", sv, (0.15, 0.15, 0.17)),
                    ("tibia_ext", tib0, (0.3, 0.6, 0.9)), ("tibia_fold", tibia(-150), (0.9, 0.4, 0.4)),
                    ("hinge_peg", peg(), (0.95, 0.6, 0.1))]:
        o = doc.addObject("Part::Feature", n); o.Shape = s; o.ViewObject.ShapeColor = c
        if n == "tibia_fold": o.ViewObject.Transparency = 60
    doc.addObject("Mesh::Feature", "foot").Mesh = foot
    doc.recompute()
    Gui.activeDocument().activeView().viewFront(); Gui.SendMsgToActiveView("ViewFit")

main()
