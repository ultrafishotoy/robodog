import Part, FreeCAD as App, FreeCADGui as Gui
# Knee clevis concept: femur=1 part cradling the servo; tibia=1 part fork that slides
# over the servo (spline-driven on +Y side, idle hinge-peg on -Y side). Hinge axis = Y,
# at X=0,Z=0. Servo output shaft points +Y (the driven/top side).
v = App.Vector; Y = v(0, 1, 0)
def cyl(r, h, base, d=Y): return Part.makeCylinder(r, h, base, d)
def box(a, b, c, base): return Part.makeBox(a, b, c, base)
def rot(s, deg, ctr=v(0, 0, 0), ax=Y):
    s = s.copy(); s.rotate(ctr, ax, deg); return s

def servo():                                              # SG90, H along hinge(Y)
    body = box(22.7, 22.5, 12.1, v(-6, -22.5, -6))        # L=X, H=Y, W=Z; gear end X=-6
    boss = cyl(2.7, 4.5, v(0, 0, 0))                      # output boss, +Y top
    return body.fuse(boss)

def femur():                                              # ONE part
    shaft = box(8, 16, 14, v(-46, -19, -7))               # proximal shaft -X
    wall  = box(26, 26, 3, v(-7, -25, -9.5))              # side wall the servo seats against
    floor = box(26, 3, 19, v(-7, -25.5, -9.5))            # bottom strap under servo
    boss  = cyl(5, 7, v(0, -30, 0)).cut(cyl(1.7, 9, v(0, -31, 0)))   # -Y peg-hole boss
    return shaft.fuse(wall).fuse(floor).fuse(boss).removeSplitter()

def tibia(fold=0.0):                                      # ONE part fork
    hub   = cyl(6, 6, v(0, -1, 0)).cut(cyl(2.5, 8, v(0, -2, 0)))     # +Y driven spline hub
    prong = cyl(5, 7, v(0, -30, 0)).cut(cyl(1.6, 9, v(0, -31, 0)))   # -Y idle peg prong
    yoke  = box(4, 35, 18, v(18, -30, -9))                # joins prongs around distal of servo
    pts = [v(0, 0, -6), v(58, 0, -3.5), v(58, 0, 3.5), v(0, 0, 9), v(0, 0, -6)]
    shank = Part.Face(Part.makePolygon(pts)).extrude(v(0, 8, 0)); shank.translate(v(0, -2, 0))
    foot  = Part.makeSphere(6, v(58, 2, 0))
    tib = hub.fuse(prong).fuse(yoke).fuse(shank).fuse(foot).removeSplitter()
    return rot(tib, fold)

def peg(): return cyl(1.5, 30, v(0, -31, 0))

nm = "knee_concept"
if nm in list(App.listDocuments()): App.closeDocument(nm)
doc = App.newDocument(nm)
for n, s, c, t in [("femur", femur(), (0.6, 0.6, 0.65), 0),
                   ("servo", servo(), (0.18, 0.18, 0.2), 0),
                   ("tibia_extended", tibia(0), (0.3, 0.6, 0.9), 0),
                   ("tibia_folded", tibia(-150), (0.9, 0.4, 0.4), 55),
                   ("hinge_peg", peg(), (0.95, 0.6, 0.1), 0)]:
    o = doc.addObject("Part::Feature", n); o.Shape = s
    o.ViewObject.ShapeColor = c; o.ViewObject.Transparency = t
doc.recompute()
Gui.activeDocument().activeView().viewAxonometric(); Gui.SendMsgToActiveView("ViewFit")
