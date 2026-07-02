# Flat-FOLD render for the SM3-SG90 dog: femurs back ~level, tibias folded ~level,
# via a CANTED knee (standing-referenced).
#
# Mechanism (directive 2): the knee hinge axis is tilted off pure-lateral (Y) toward +X
# by ALPHA, with the cant's NEUTRAL (zero lateral offset) set AT the standing knee angle
# (+45). Consequence:
#   - STANDING pose is the un-canted geometry  -> foot stays dead-centered (no track offset).
#   - folding PAST standing swings the shin sideways (+Y) -> it clears the femur when folded.
# Verified (ref/iter/cant_std.txt): standing shaft Y == [-9.5,9.5] (centered) for all ALPHA;
# at ALPHA=30/FOLD=160 the folded shin^femur drops to ~150mm3 (a sliver, distally clear).
# "Not fully flat is OK" (user) -> FOLD=160, not 180.
#
# This script is the POSE (kinematics) preview. The matching physical change -- canting the
# femur knee-servo pocket + knuckle by ALPHA -- is the geometry bake-in step (leg4/leg5) and
# is NOT yet in dog.py; standing geometry is unchanged.
#
# AUDIT LIMITS (2026-07, verified against dog.py geometry -- this preview renders NO covers and a
# simplified frame, so it cannot see them):
#   - PIT=0 is NOT reachable: the front hips' coxa_rear barrel is coaxial with the thigh at 0deg
#     (geometrically unresolvable, dog.py sweep-clear note), and the knee-end of the thigh crosses
#     the covers' INTACT central wall band |x|<12 + the retention flange + the deck edge. The thigh
#     re-enters the relieved window only at PIT >= ~26-31deg -- treat that as the real fold floor.
#   - The canted fold splays each foot ~62mm outboard: folded footprint ~208mm wide, ~68mm proud
#     of the shell per side. Fine for a shelf pose; not a transport-box width.
#
# Run in FreeCAD:  exec(open(r"C:/ultrafish/3dprint/sm3-sg90/foldflat.py").read())
import FreeCAD as App, FreeCADGui as Gui, Part, math
exec(open(r"C:/ultrafish/3dprint/sm3-sg90/dog.py").read())   # builders + place() + globals (O, HP, Y, rot, ...)
v = App.Vector
femur_loft = femur_loft_smooth
YEL=(0.86,0.70,0.10); DRK=(0.15,0.15,0.15); GRY=(0.60,0.60,0.62); FRM=(0.32,0.34,0.38)

ALPHA, FOLD, PIT = 30.0, 160.0, 0.0     # knee cant (deg); knee fold (feet-down dir); hip pitch (femur ~level)
ar = math.radians(ALPHA); AX = v(math.sin(ar), math.cos(ar), 0.0)   # canted hinge axis: Y tilted toward +X
# standing-referenced canted fold: start from the standing-neutral tibia (tibiaF(45), in-plane),
# then rotate the extra (FOLD-45) about the CANTED axis -> standing stays centered, fold swings clear.
tibC = rot(tibiaF(45.0), FOLD-45.0, O, AX)
fem  = femur()
femP = rot(fem, PIT, HP, Y); tibP = rot(tibC, PIT, HP, Y)
cx, cxr, s1r = coxa(), coxa_rear(), servo1_rear()
leg      = [("coxa", cx,  YEL), ("femur", femP, YEL), ("tibia", tibP, DRK), ("servo1", servo1(), GRY)]
leg_rear = [("coxa", cxr, YEL), ("femur", femP, YEL), ("tibia", tibP, DRK), ("servo1", s1r,       GRY)]
hipX, hipY, hipZ = BL/2 - HIP_INSET, BW/2 + HIP_OUT, HIP_DZ
parts = []
for sx in (1,-1):
    for sy in (1,-1):
        L4 = (leg_rear if sx>0 else leg) if KNEE_BACK else (leg if sx>0 else leg_rear)
        parts += place(L4, sx, sy, v(sx*hipX, sy*hipY, hipZ))

bz0 = HIP_DZ - BH + 7                                          # body bottom (shoulders at deck level)
body = roundbox(BL+RUMP, BW, BH, v(-(BL/2+RUMP), -BW/2, bz0), BR)
hW = 0.45*BW; head = roundbox(34.0, hW, BH+4.0, v(BL/2-6, -hW/2, bz0-4.0), 7.0)
hxc = BL/2 - HIP_INSET; fx0, fx1, fy = -(hxc+22.0), hxc+22.0, BW/2-5
floor = roundbox(fx1-fx0, 2*fy, 5.0, v(fx0,-fy, bz0-1), 2.0)
railL = box(fx1-fx0, 4.0, 14.0, v(fx0, fy-4, bz0+4)); railR = box(fx1-fx0, 4.0, 14.0, v(fx0, -fy, bz0+4))
deck  = roundbox(fx1-fx0, 2*fy, 5.0, v(fx0,-fy, bz0+24), 2.0)
frame = floor.fuse(railL).fuse(railR).fuse(deck).removeSplitter()
parts += [("body", body, YEL), ("head", head, YEL), ("frame", frame, FRM)]

dz = -min(s.BoundBox.ZMin for _,s,_ in parts)
doc = App.ActiveDocument or App.newDocument("foldflat")
for o in list(doc.Objects):
    try: doc.removeObject(o.Name)
    except Exception: pass
for n,s,c in parts:
    s2 = s.copy(); s2.translate(v(0,0,dz))
    ob = doc.addObject("Part::Feature", n); ob.Shape = s2; ob.ViewObject.ShapeColor = c
g = box(440, 280, 2, v(-220,-140,-2)); go = doc.addObject("Part::Feature","ground")
go.Shape = g; go.ViewObject.ShapeColor=(0.82,0.82,0.85); go.ViewObject.Transparency=25
doc.recompute()
print("foldflat ALPHA=%.0f FOLD=%.0f PIT=%.0f : belly/frame floor %.1f mm above ground" %
      (ALPHA, FOLD, PIT, frame.BoundBox.ZMin + dz))
view = Gui.activeDocument().activeView(); view.setCameraType("Orthographic")
view.viewLeft();      Gui.SendMsgToActiveView("ViewFit")
view.saveImage(r"C:/ultrafish/3dprint/sm3-sg90/ref/iter/foldflat_side.png", 1300, 850, "White")
view.viewIsometric(); Gui.SendMsgToActiveView("ViewFit")
view.saveImage(r"C:/ultrafish/3dprint/sm3-sg90/ref/iter/foldflat_iso.png",  1300, 950, "White")
print("saved foldflat_side.png + foldflat_iso.png")
