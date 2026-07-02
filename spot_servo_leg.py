import FreeCAD as App, FreeCADGui as Gui, Part, os, math
# SPOT SERVO LEG v1 — marries the VERIFIED leg5 SG90 joints (rounded-knuckle direct-drive
# knee, hip-pitch driven clevis, coxa hip-roll barrel; gates already passed) with the
# SMOOTH analytic-ellipse Spot skin from spot_leg.py. Only the cosmetic loft is swapped:
# the fused servo cradle (knee) + clevis (hip) boxes ARE the lateral joint bulges, so the
# segments stay thin/Spot-like while each joint still swallows a 22.5mm-axis SG90.
# Frame (leg4/5): bone along X, hinge axis Y (lateral), profile in Z (the side silhouette).
_c = open(r"C:/ultrafish/3dprint/sm3-sg90/leg5.py").read()
exec(_c[:_c.rfind("\nmain5()")])                 # leg5(=>leg4) defs+globals, NO main5()

# ---- smooth analytic-ellipse ring in the Y-Z plane at station X=cx (lofts along X) ----
def ering(cx, cz, hz, hy):                        # hz = profile half (Z), hy = lateral half (Y)
    c = Part.Circle(v(0, 0, 0), v(0, 0, 1), 1.0)  # unit circle, XY plane
    w = Part.Wire(c.toShape()).transformGeometry(App.Matrix(hz, 0, 0, 0, 0, hy, 0, 0, 0, 0, 1, 0))
    w.rotate(O, Y, 90.0)                          # plane normal Z -> X (major hz -> Z, hy stays Y)
    w.translate(v(cx, 0.0, cz))
    return Part.Wire(w.Edges)
def _sloft(wires):
    s = Part.makeLoft(wires, True, False).removeSplitter()   # B-spline (ruled=False) -> smooth
    so = s.Solids
    return max(so, key=lambda x: x.Volume) if len(so) > 1 else s

# ---- OVERRIDE leg4's faceted lofts with smooth thin Spot planks/blades ----
def femur_loft():                                 # thin smooth YELLOW plank, hip(-X) -> knee(0)
    PF = sorted((x + FDX, zb + FDZ, zt + FDZ) for x, zb, zt in FENV)
    xh = PF[0][0]; N = 24; wires = []
    for i in range(N + 1):
        f = i / N; xi = xh * (1.0 - f)            # xh(neg, hip) -> 0 (knee)
        zb, zt = _interp(PF, xi); zc = (zb + zt) / 2.0
        hz = max((zt - zb) / 2.0, 8.0)            # subsumes servo fore-aft; varying = Spot side taper (hy const -> no B-spline overshoot)
        hy = 13.0                                 # FAT constant 26mm -> wraps the 22.5 servo at every station; no ramp -> no overshoot, knee gate stays ~0
        wires.append(ering(xi, zc, hz, hy))
    try:
        sh = _sloft(wires)
        if sh.isValid() and len(sh.Solids) == 1: return sh
        print("  femur_loft INVALID -> fallback")
    except Exception as e:
        print("  femur_loft FALLBACK:", e)
    return plate(FENV, T, FDX, FDZ, -T / 2)

def tibia_blade():                                # thin smooth BLACK blade, knee -> ankle
    PT = sorted((x + TDX, zb + TDZ, zt + TDZ) for x, zb, zt in TENV)
    xtip = PT[-1][0]; X0 = 12.0; N = 22; wires = []
    for i in range(N + 1):
        t = i / N; xi = X0 + (xtip - X0) * t
        zb, zt = _interp(PT, xi); zc = (zb + zt) / 2.0
        hz = max((zt - zb) / 2.0, 6.0)            # reads fat near the knee, slims toward ankle
        hy = 8.0 - 5.0 * t                        # FAT knee 8 (16mm) wraps clevis/servo -> slim ankle 3 (6mm); modest ramp limits overshoot
        zc += -1.5 * math.sin(math.pi * t)        # gentle forward bow -> Spot sweep
        wires.append(ering(xi, zc, hz, hy))
    try:
        bl = _sloft(wires)
        if bl.isValid() and len(bl.Solids) == 1: return bl
        print("  tibia_blade INVALID -> fallback")
    except Exception as e:
        print("  tibia_blade FALLBACK:", e)
    return plate(TENV, SH, TDX, TDZ, -SH / 2)

# ---- the fat tibia gets a rounded Y-through GAP in the upper shin (fork look + fold relief) ----
_tibia_core = tibia                               # leg4's assembled tibia (fat blade + clevis + rounded knuckle)
GAP_R, GAP_H, GAP_F = 5.0, 6.0, 0.30              # obround radius / half-straight / position (frac of shin length from knee)
def tibia(fold=0.0):
    tb = _tibia_core(0.0)
    bb = tb.BoundBox
    gx = bb.XMin + GAP_F * bb.XLength             # upper shin, clear of the clevis (X<12)
    gz = bb.ZMin + 0.50 * bb.ZLength
    slot = (cyl(GAP_R, 60, v(gx, -30, gz + GAP_H), Y)
            .fuse(cyl(GAP_R, 60, v(gx, -30, gz - GAP_H), Y))
            .fuse(box(2 * GAP_R, 60, 2 * GAP_H, v(gx - GAP_R, -30, gz - GAP_H))))   # Y-through obround = rounded gap
    try:
        cut = tb.cut(slot).removeSplitter()
        fs = cut.Solids
        if cut.isValid() and len(fs) >= 1:
            tb = max(fs, key=lambda s: s.Volume) if len(fs) > 1 else cut
    except Exception as e:
        print("  tibia gap FALLBACK:", e)
    return rot(tb, fold)

def main_servo():
    cx, s2, fem, s3, tib0 = coxa(), servo2(), femur(), servo(), tibia(0)
    L = []
    def pr(s): L.append(s); print(s)
    pr("=== SPOT SERVO LEG v1 (verified joints + smooth Spot skin) ===")
    pr("  HX=%.1f HZ=%.1f RPROX=%.1f" % (HX, HZ, RPROX))
    for n, s in [("coxa", cx), ("femur", fem), ("tibia0", tib0)]:
        b = s.BoundBox
        pr("  %-7s X=%6.1f Y=%5.1f Z=%6.1f vol=%8.0f solids=%d" % (n, b.XLength, b.YLength, b.ZLength, s.Volume, len(s.Solids)))
    fsk, tsk = femur_loft(), tibia_blade()
    pr("=== SERVO ENCLOSURE (skin lateral Y vs SG90 22.5mm shaft-axis) ===")
    pr("  femur skin Y=%.1f (knee 28 target)  tibia skin Y=%.1f (forks via gap)  servo=22.5" % (fsk.BoundBox.YLength, tsk.BoundBox.YLength))
    pr("=== KNEE FOLD (must be ~0 at rest 0deg) ===")
    for a in (0, 60, 110):
        pr("  fold %4d  interf=%8.1f" % (a, fem.common(rot(tib0, -a)).Volume))
    pr("=== HIP-PITCH (low at neutral) ===")
    for a in (-45, 0, 45):
        pr("  pitch %+4d interf=%8.1f" % (a, cx.common(rot(fem, a, HP, Y)).Volume))
    RDIR = r"C:/ultrafish/3dprint/sm3-sg90/ref/iter"; os.makedirs(RDIR, exist_ok=True)
    try: open(RDIR + "/servoleg_gates.txt", "w").write("\n".join(L) + "\n")
    except Exception: pass

    YEL, DRK, GRY = (.95, .74, .09), (.16, .16, .18), (.55, .53, .50)
    def shot(docname, parts, fname, views):
        if docname in list(App.listDocuments()): App.closeDocument(docname)
        doc = App.newDocument(docname)
        for p in parts:
            n, s, c = p[0], p[1], p[2]; tr = p[3] if len(p) > 3 else 0
            o = doc.addObject("Part::Feature", n); o.Shape = s
            try: o.ViewObject.ShapeColor = c
            except Exception: pass
            try: o.ViewObject.Deviation = 0.02
            except Exception: pass
            try:
                if tr: o.ViewObject.Transparency = tr
            except Exception: pass
        doc.recompute()
        gv = Gui.activeDocument().activeView()
        for vn, vf in views:
            getattr(gv, vf)(); Gui.SendMsgToActiveView("ViewFit")
            gv.saveImage(RDIR + "/servoleg_" + fname + "_" + vn + ".png", 1100, 850, "White")
    # extended leg, 3 ortho views
    shot("spotsv_x", [("coxa", cx, GRY), ("servo2", s2, DRK), ("femur", fem, YEL), ("servo3", s3, DRK), ("tibia", tib0, DRK)],
         "x", [("side", "viewFront"), ("front", "viewRight"), ("iso", "viewAxonometric")])
    # posed standing stance (hip-pitch + knee fold) so it reads as a Spot leg
    HPI, KF = 28.0, 52.0
    femP = rot(fem, HPI, HP, Y); s3P = rot(s3, HPI, HP, Y); tibP = rot(tibia(-KF), HPI, HP, Y)
    shot("spotsv_p", [("coxa", cx, GRY), ("femur", femP, YEL), ("servo3", s3P, DRK), ("tibia", tibP, DRK)],
         "pose", [("side", "viewFront"), ("iso", "viewAxonometric")])
    # enclosure check: translucent skin + SOLID RED servos -> you SEE whether the servos sit inside the fat skin
    RED = (.90, .12, .12)
    shot("spotsv_e", [("coxa", cx, GRY, 55), ("servo2", s2, RED), ("femur", fem, YEL, 55), ("servo3", s3, RED), ("tibia", tib0, DRK, 55)],
         "encl", [("side", "viewFront"), ("front", "viewRight"), ("iso", "viewAxonometric")])
    pr("  servo leg rendered (fat + tibia gap + enclosure)")

main_servo()
