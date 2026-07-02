import FreeCAD as App, FreeCADGui as Gui, Part, os, math
# SPOT DOG v3 — corrected per multi-agent critique vs the real BD Spot photo.
# Kills the "footstool / curved-table-leg" look: legs stand UPRIGHT (no front/back sawhorse mirror),
# long legs so the slim-beam body FLOATS high, forward sensor head (gives it a front), long flat
# near-parallel yellow thigh PLANK, straight flat thin black shin BLADE, small foot, hidden hip,
# small black knee joint. Smooth analytic-ellipse lofts (no facet stripes).
v = App.Vector
RDIR = r"C:/ultrafish/3dprint/sm3-sg90/ref/iter"; os.makedirs(RDIR, exist_ok=True)
TH = 65.0
THIGH_L = 1.30 * TH                       # long thigh (~85mm)
SHIN_L = 1.35 * TH                        # shin marginally longer (~88mm)

def ring(cx, cz, hx, hy):                 # smooth analytic ellipse, major hx (fore-aft X), minor hy (lateral Y)
    e = Part.Ellipse(v(cx, 0.0, cz), max(hx, hy), min(hx, hy))
    return Part.Wire(e.toShape())
def loft(wires):
    s = Part.makeLoft(wires, True, False).removeSplitter()
    so = s.Solids; return max(so, key=lambda x: x.Volume) if len(so) > 1 else s
def rot(s, deg, ctr=v(0, 0, 0)): s = s.copy(); s.rotate(ctr, v(0, 1, 0), deg); return s
def rotvec(p, deg):
    a = math.radians(deg); c = math.cos(a); si = math.sin(a)
    return v(p.x * c + p.z * si, p.y, -p.x * si + p.z * c)

def thigh():                              # LONG FLAT near-parallel yellow PLANK, gentle forward lead
    L = THIGH_L; N = 18; wires = []
    for i in range(N + 1):
        t = i / N; z = -L * t
        xoff = 10.0 * t                   # gentle monotonic forward lead (no horn flare)
        hx = 19.0 - 9.0 * max(0.0, (t - 0.7) / 0.3)   # ~38mm fore-aft most of length, necks to ~20 only at the knee
        hy = 7.0 - 2.0 * t                # FLAT lateral: 14 -> 10mm (thin panel)
        wires.append(ring(xoff, z, hx, hy))
    return loft(wires)

def shin():                               # STRAIGHT FLAT thin black BLADE
    L = SHIN_L; N = 16; wires = []
    for i in range(N + 1):
        t = i / N; z = -L * t
        xoff = 0.5 * math.sin(math.pi * t)            # essentially straight
        hx = 9.5 - 2.0 * t                # flat blade, near-constant fore-aft: 9.5 -> 7.5 (no spindle)
        hy = 3.2 - 1.4 * t                # thin lateral plate: 3.2 -> 1.8
        wires.append(ring(xoff, z, hx, hy))
    return loft(wires)

def hipcap():                             # small hip joint (sunk into the body)
    return Part.makeSphere(9.0).transformGeometry(App.Matrix(1, 0, 0, 0, 0, 0.62, 0, 0, 0, 0, 1, 0))
def foot():
    # small flattened foot PAD (not a ball): oblate dome with a FLAT SOLE, blends into the shin tip
    s = Part.makeSphere(6.0).transformGeometry(App.Matrix(1.25, 0, 0, 0, 0, 0.9, 0, 0, 0, 0, 0.6, 0))
    return s.cut(Part.makeBox(40, 40, 40, v(-20, -20, -42.6)))   # flat sole at local z=-2.6

def build():
    th, sh, hc = thigh(), shin(), hipcap()
    TILT, RAKE = -8.0, 16.0               # near-vertical thigh; shin rakes the foot straight down under the hip
    thP = rot(th, TILT)
    kp = rotvec(v(0, 0, -THIGH_L), TILT)
    shP = rot(sh, RAKE); shP.translate(kp)
    fp = rotvec(v(0, 0, -SHIN_L), RAKE).add(kp)
    ft = foot(); ft.translate(fp)
    kn = Part.makeSphere(5.0); kn.translate(kp)       # small black knee joint
    return hc, thP, shP, kn, ft, kp, fp

YEL, BLK = (.96, .75, .08), (.13, .13, .15)
def shot(parts, fname, views):
    nm = "spotleg"
    if nm in list(App.listDocuments()): App.closeDocument(nm)
    doc = App.newDocument(nm)
    for n, s, c in parts:
        o = doc.addObject("Part::Feature", n); o.Shape = s
        try: o.ViewObject.ShapeColor = c
        except Exception: pass
        try: o.ViewObject.Deviation = 0.02
        except Exception: pass
    doc.recompute()
    gv = Gui.activeDocument().activeView()
    for vn, vf in views:
        getattr(gv, vf)(); Gui.SendMsgToActiveView("ViewFit")
        gv.saveImage(RDIR + "/spot_" + fname + "_" + vn + ".png", 1100, 850, "White")

hc, thP, shP, kn, ft, kp, fp = build()
L = []
def pr(s): L.append(s); print(s)
pr("=== SPOT LEG v3 (critique-corrected) ===")
for n, s in [("hipcap", hc), ("thigh", thP), ("shin", shP), ("foot", ft)]:
    b = s.BoundBox
    pr("  %-6s X=%6.1f Y=%5.1f Z=%6.1f vol=%8.0f solids=%d" % (n, b.XLength, b.YLength, b.ZLength, s.Volume, len(s.Solids)))
pr("  knee=(%.1f,%.1f,%.1f)  foot=(%.1f,%.1f,%.1f)" % (kp.x, kp.y, kp.z, fp.x, fp.y, fp.z))
legparts = [("hip", hc, YEL), ("thigh", thP, YEL), ("shin", shP, BLK), ("knee", kn, BLK), ("foot", ft, BLK)]
shot(legparts, "leg", [("side", "viewFront"), ("iso", "viewAxonometric"), ("front", "viewRight")])

# ---- FULL DOG: slim beam body + forward sensor head + 4 UPRIGHT legs (mirror L/R ONLY) ----
def roundbox(a, b, c, base, r):
    bx = Part.makeBox(a, b, c, base)
    try: bx = bx.makeFillet(r, bx.Edges)
    except Exception: pass
    return bx
BL, BW, BH = 3.7 * TH, 1.05 * TH, 0.60 * TH         # NARROW beam (SM3-like): 240 x 68 x 39
body = roundbox(BL, BW, BH, v(-BL / 2, -BW / 2, -BH / 2), 11.0)
head = roundbox(45.0, 46.0, 36.0, v(BL / 2 - 15, -23, BH / 2 - 36), 8.0)   # forward sensor head, juts ~30 past front, top flush
dogparts = [("body", body, YEL), ("head", head, YEL)]
for sx in (1, -1):                       # front / back  (NO front/back mirror -> kills the sawhorse splay)
    for sy in (1, -1):                   # left / right
        hipPos = v(sx * (BL / 2 - 40), sy * (BW / 2 - 2), 0.0)   # body SIDES, inset from ends, at vertical centre
        for n, s, c in legparts:
            s2 = s
            if sy < 0: s2 = s2.mirror(v(0, 0, 0), v(0, 1, 0))    # left/right
            if sx < 0: s2 = s2.mirror(v(0, 0, 0), v(1, 0, 0))    # front/back: front elbows fwd, rear knees back (subtle - legs are upright now)
            s2 = s2.copy(); s2.translate(hipPos)
            dogparts.append(("%s_%d%d" % (n, sx, sy), s2, c))
shot(dogparts, "dog", [("side", "viewFront"), ("iso", "viewAxonometric"), ("front", "viewRight")])
try: open(RDIR + "/spot_gates.txt", "w").write("\n".join(L) + "\n")
except Exception: pass
pr("  leg + dog rendered (dog %d parts)" % len(dogparts))
