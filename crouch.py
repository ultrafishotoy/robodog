# Feet-down CROUCH render for the SM3-SG90 dog.
# A true belly-on-ground lie-down is geometrically impossible with this 150mm leg
# (femur 68 + tibia 82): folding feet-down until the belly reaches the floor needs a
# ~175deg knee bend (femur^shin ~7700mm3 -> self-collision). So this is the achievable
# rest pose: femur pitched steeply down, knee folded the STANDING/feet-down direction
# (tibiaF(+)), feet planted, body sunk onto the folded legs (~half standing height).
# Knee fold ~100deg here -> femur^shin ~780 (needs a femur-FRONT relief, relief2, to be
# physically clean / to crouch deeper). Pose only; does NOT change dog.py.
#
# Run in FreeCAD:  exec(open(r"C:/ultrafish/3dprint/sm3-sg90/crouch.py").read())
import FreeCAD as App, FreeCADGui as Gui, Part
exec(open(r"C:/ultrafish/3dprint/sm3-sg90/dog.py").read())   # builders + place() + globals
v = App.Vector
femur_loft = femur_loft_smooth
YEL=(0.86,0.70,0.10); DRK=(0.15,0.15,0.15); GRY=(0.60,0.60,0.62); FRM=(0.32,0.34,0.38)

PIT, KN = 78.0, 100.0                       # hip pitch (femur steeply down), knee fold (feet-DOWN dir)
fem  = femur()
femP = rot(fem, PIT, HP, Y); tibP = rot(tibiaF(KN), PIT, HP, Y)
cx, cxr, s1r = coxa(), coxa_rear(), servo1_rear()
leg      = [("coxa", cx,  YEL), ("femur", femP, YEL), ("tibia", tibP, DRK), ("servo1", servo1(), GRY)]
leg_rear = [("coxa", cxr, YEL), ("femur", femP, YEL), ("tibia", tibP, DRK), ("servo1", s1r,       GRY)]
hipX, hipY, hipZ = BL/2 - HIP_INSET, BW/2 + HIP_OUT, HIP_DZ
parts = []
for sx in (1,-1):
    for sy in (1,-1):
        L4 = (leg_rear if sx>0 else leg) if KNEE_BACK else (leg if sx>0 else leg_rear)
        parts += place(L4, sx, sy, v(sx*hipX, sy*hipY, hipZ))

bz0 = HIP_DZ - BH + 7                                          # body bottom -- SAME formula as dog.py (audit #31: the old BH/2+6 sat the body 15.5mm too high, invalidating the belly-height readout)
body = roundbox(BL+RUMP, BW, BH, v(-(BL/2+RUMP), -BW/2, bz0), BR)
hW = 0.45*BW; head = roundbox(34.0, hW, BH+4.0, v(BL/2-6, -hW/2, bz0-4.0), 7.0)
hxc = BL/2 - HIP_INSET; fx0, fx1, fy = -(hxc+22.0), hxc+22.0, BW/2-5
floor = roundbox(fx1-fx0, 2*fy, 5.0, v(fx0,-fy, bz0-1), 2.0)
railL = box(fx1-fx0, 4.0, 14.0, v(fx0, fy-4, bz0+4)); railR = box(fx1-fx0, 4.0, 14.0, v(fx0, -fy, bz0+4))
deck  = roundbox(fx1-fx0, 2*fy, 5.0, v(fx0,-fy, bz0+24), 2.0)
frame = floor.fuse(railL).fuse(railR).fuse(deck).removeSplitter()
parts += [("body", body, YEL), ("head", head, YEL), ("frame", frame, FRM)]

dz = -min(s.BoundBox.ZMin for _,s,_ in parts)
doc = App.ActiveDocument or App.newDocument("crouch")
for o in list(doc.Objects):
    try: doc.removeObject(o.Name)
    except Exception: pass
for n,s,c in parts:
    s2 = s.copy(); s2.translate(v(0,0,dz))
    ob = doc.addObject("Part::Feature", n); ob.Shape = s2; ob.ViewObject.ShapeColor = c
g = box(440, 280, 2, v(-220,-140,-2)); go = doc.addObject("Part::Feature","ground")
go.Shape = g; go.ViewObject.ShapeColor=(0.82,0.82,0.85); go.ViewObject.Transparency=25
doc.recompute()
print("crouch PITCH=%.0f KNEE=%.0f : belly/frame floor %.1f mm above ground (rest on folded legs, feet down)" %
      (PIT, KN, frame.BoundBox.ZMin + dz))
view = Gui.activeDocument().activeView(); view.setCameraType("Orthographic")
view.viewFront();     Gui.SendMsgToActiveView("ViewFit")
view.saveImage(r"C:/ultrafish/3dprint/sm3-sg90/ref/iter/crouch_side.png", 1300, 850, "White")
view.viewIsometric(); Gui.SendMsgToActiveView("ViewFit")
view.saveImage(r"C:/ultrafish/3dprint/sm3-sg90/ref/iter/crouch_iso.png",  1300, 950, "White")
print("saved crouch_side.png + crouch_iso.png")
