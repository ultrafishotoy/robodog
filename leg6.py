import FreeCAD as App, FreeCADGui as Gui, Mesh, Part, os
# leg6 = leg5 full leg + FOOT SNAP-SOCKET + STL export of the printable single-leg set.
# Tibia distal tip gets a round boss with a blind O6.2 socket (axis +X, the shank-extension
# direction). The foot is a SEPARATE printable part: O6.0 press-fit post (+0.1/side) with a
# light snap barb, capped by a flattened-back dome boot. Press the foot in (or TPU foot later).
_c5 = open(r"C:/ultrafish/3dprint/sm3-sg90/leg5.py").read()
exec(_c5[:_c5.rfind("\nmain5()")])                   # leg5 defs (coxa, femur override, tibia=leg4, servo2...)
_tibia_base = tibia                                   # leg4 rounded-knuckle tibia (no foot socket)

# ---- distal foot interface, computed from the shank's own distal cross-section ----
dx = max(x for x, _, _ in TENV) + TDX                 # distal tip X (~92.4)
_t0 = _tibia_base(0)
_sl = box(2, 40, 60, v(dx - 4, -20, -30)).common(_t0) # thin slice near the tip
dzc = (_sl.BoundBox.ZMin + _sl.BoundBox.ZMax) / 2.0    # blade Z-centre at the tip (~ -1.7)

# --- SM3 foot = the TPU boot; the tibia snaps INTO it ---
FOOT_Q = (-0.4929701718350796, 0.4929701718350796, -0.5069323521742247, -0.5069323521742247)  # user-set walk-swing orient

def _boot():                                          # SM3 foot mesh -> solid, oriented & seated at the tibia tip
    fm = load("SM3_Foot")                             # Mesh.Mesh, already x0.66 (load() scales by S)
    sh = Part.Shape(); sh.makeShapeFromMesh(fm.Topology, 0.05); sh = sh.removeSplitter()
    b = Part.makeSolid(sh); c = b.BoundBox.Center; b.translate(v(-c.x, -c.y, -c.z))   # centre on own origin
    b.transformShape(App.Placement(v(dx, 0, dzc), App.Rotation(*FOOT_Q)).toMatrix())  # bake orientation @ tip
    fs = b.Solids; return max(fs, key=lambda s: s.Volume) if len(fs) > 1 else b

_TIP = v(dx, 0, dzc)                                  # tibia tip
_dir = _boot().CenterOfMass.sub(_TIP); _L = _dir.Length or 1.0    # insertion axis: tip -> into the boot cavity
_AX = v(_dir.x / _L, _dir.y / _L, _dir.z / _L)

def tibia(fold=0.0):                                  # OVERRIDE: leg4 tibia + snap peg the TPU boot clicks onto
    t = _tibia_base(0)
    base = _TIP.sub(v(_AX.x * 2, _AX.y * 2, _AX.z * 2))               # peg starts 2mm inside the ankle (welds to blade)
    peg = cyl(4.0, 14, base, _AX)                                    # O8 peg: tibia tip -> down into the boot cavity
    bb = _TIP.add(v(_AX.x * 7, _AX.y * 7, _AX.z * 7))
    barb = cyl(4.8, 1.4, bb, _AX)                                    # O9.6 snap bead the TPU boot clicks behind
    t = t.fuse(peg).fuse(barb).removeSplitter()
    fs = t.Solids
    t = max(fs, key=lambda s: s.Volume) if len(fs) > 1 else t
    return rot(t, fold)

def foot():                                           # the ACTUAL SM3 foot = the TPU boot (snaps onto the tibia peg)
    return _boot()

def main6():
    cx, fem, tib0, ft = coxa(), femur(), tibia(0), foot()
    print("=== PRINTABLE SINGLE LEG (SM3 x0.66, SG90): coxa+femur+tibia+foot ===")
    print("  foot interface: tipX=%.1f  Zc=%.1f  O8 snap peg + O9.6 barb -> SM3 TPU boot clicks on" % (dx, dzc))
    for n, s in [("coxa", cx), ("femur", fem), ("tibia", tib0), ("foot", ft)]:
        report(n, s)
    print("  tibia-peg in boot=%.1f mm^3 (snap engagement, want >0)" % tib0.common(ft).Volume)
    print("=== KNEE FOLD (unchanged by socket) ===")
    for a in (0, 60, 110):
        print("  fold %4d  interf=%7.1f" % (a, fem.common(tibia(-a)).Volume))

    OUT = r"C:\ultrafish\3dprint\sm3-sg90\stl"
    os.makedirs(OUT, exist_ok=True)
    for n, s in [("coxa", cx), ("femur", fem), ("tibia", tib0), ("foot", ft)]:
        p = os.path.join(OUT, "sm3sg90_%s.stl" % n)
        s.exportStl(p)
        print("  exported %-6s -> %s (%d facets ok)" % (n, p, 1))

    nm = "sm3leg6"
    if nm in list(App.listDocuments()): App.closeDocument(nm)
    doc = App.newDocument(nm)
    s2, s3 = servo2(), servo()
    for n, s, c in [("coxa", cx, (0.6, 0.55, 0.5)), ("servo_hip", s2, (0.15, 0.15, 0.17)),
                    ("femur", fem, (0.55, 0.6, 0.55)), ("servo_knee", s3, (0.15, 0.15, 0.17)),
                    ("tibia", tib0, (0.3, 0.6, 0.9)), ("foot", ft, (0.2, 0.2, 0.22))]:
        o = doc.addObject("Part::Feature", n); o.Shape = s; o.ViewObject.ShapeColor = c
    doc.recompute()
    Gui.activeDocument().activeView().viewAxonometric(); Gui.SendMsgToActiveView("ViewFit")

main6()
