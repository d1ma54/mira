# r120_2912.py IN OUT : U106 adjust without a T-joint (29.12.2026, asked by the user).
# R120 is turned by 90 degrees so that its pad 2 stands right above pin 1 of U106: pin 1 -> R120.2 -> R121.1 is one chain through the pad centres.
# +15 V goes from pin 2 up and right into R120.1 with one wide arc. R121 and its ground via move by 0.05 mm (courtyards). Then drops_silk.py --in for the teardrops.
import sys, math, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); F = b.GetLayerID('F.Cu'); VIA = pcbnew.PCB_VIA_T
A, P15, G = 'Net-(U106-ADJ)', '+15V', 'GND'
V = lambda x, y: pcbnew.VECTOR2I(round(x * 1e6), round(y * 1e6)); mm = lambda v: v / 1e6
def pad(r, n): return next(p.GetPosition() for p in b.FindFootprintByReference(r).Pads() if p.GetNumber() == n)
def inside(v, q): return q[0] < mm(v.x) < q[2] and q[1] < mm(v.y) < q[3]
AREAS = {A: (147, 28, 149.95, 31.5), P15: (145.5, 28, 146.6, 31.5), G: (151, 28.5, 152.3, 31.6)}
C152 = lambda t: t.GetNetname() == A and t.GetStart().y == t.GetEnd().y and mm(t.GetStart().y) > 31
n = 0
for t in list(b.GetTracks()):
    q = AREAS.get(t.GetNetname())
    if q and (t.Type() == VIA or t.GetLayer() == F) and inside(t.GetStart(), q) and inside(t.GetEnd(), q) and not C152(t): b.Delete(t); n += 1
for z in list(b.Zones()):
    if z.IsTeardropArea() and z.GetNetname() in AREAS and z.IsOnLayer(F) and inside(z.GetBoundingBox().GetCenter(), AREAS[z.GetNetname()] if z.GetNetname() != A else (147, 28, 149.95, 30.7)): b.Delete(z); n += 1
print('removed', n)
u1, u2 = pad('U106', '1'), pad('U106', '2'); u2 = min((p.GetPosition() for p in b.FindFootprintByReference('U106').Pads() if p.GetNumber() == '2'), key=lambda v: v.y)
r1 = b.FindFootprintByReference('R121'); r1.Move(V(.05, 0))
r0 = b.FindFootprintByReference('R120'); r0.SetOrientationDegrees(90)
if pad('R120', '2').y < pad('R120', '1').y: r0.SetOrientationDegrees(270)
d = pcbnew.VECTOR2I(u1.x, pad('R121', '1').y) - pad('R120', '2'); r0.Move(d)
def tr(net, p, q, w, mid=None):
    t = pcbnew.PCB_ARC(b) if mid is not None else pcbnew.PCB_TRACK(b)
    if mid is not None: t.SetMid(mid)
    t.SetStart(p); t.SetEnd(q); t.SetWidth(round(w * 1e6)); t.SetLayer(F); t.SetNet(b.FindNet(net)); b.Add(t)
XY = pcbnew.VECTOR2I; k = 1 - math.sqrt(.5)
tr(A, u1, pad('R120', '2'), .21); tr(A, pad('R120', '2'), pad('R121', '1'), .21)
e = pad('R120', '1'); R = 1000000
tr(P15, u2, XY(u2.x, e.y + R), .3); tr(P15, XY(u2.x, e.y + R), XY(u2.x + R, e.y), .3, XY(round(u2.x + k * R), round(e.y + k * R))); tr(P15, XY(u2.x + R, e.y), e, .3)
g, c = pad('R121', '2'), pad('C152', '2'); r = 400000
v = pcbnew.PCB_VIA(b); v.SetPosition(XY(g.x, 30350000)); v.SetNet(b.FindNet(G)); v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetWidth(500000); v.SetDrill(300000); b.Add(v)
tr(G, g, v.GetPosition(), .4); tr(G, v.GetPosition(), XY(g.x, c.y - r), .4); tr(G, XY(g.x, c.y - r), XY(g.x - r, c.y), .4, XY(round(g.x - k * r), round(c.y - k * r))); tr(G, XY(g.x - r, c.y), c, .4)
b.Save(sys.argv[2])
