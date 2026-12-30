"""line.py IN OUT : section 6, the line switch U#05 and the way to the slot (30.12.2026). The same in all 16 channels.
line: one width, 0.2 mm = 80 % of the 0.25 mm pads, from the switch to the slot contact (before: 0.2 and 0.3). One straight bar under the switch joins pins 16 and 13,
      R#13 and the way down; the way down stands exactly above the slot contact, so there is no slanted piece. Before, half of the channels went to the contact at 45 degrees.
conn: pins 14 and 15 were joined twice, on the surface and on the inner layer, each with its own microvia: one microvia and the surface bridge stay, 16 microvias less.
gnd:  leftovers of old 0.1 mm tracks on the ground pads of C#15, C#17, C#19 removed: the pads have their own vias.
tried and dropped: C#15 0.25 mm further from R#13, to give +15 V more room. Its ground via then hits the fast pairs TRIG, TX2 and TX7 on In4.
Local x, y are counted from the middle of U#05; x is mirrored on the front side."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../finish')); import lay; from lay import *
b = load(sys.argv[1]); Y = 2.62          # as far from F on the inner layer (y 2.4) as before, on its other side; 0.6 mm to the pads of CONN instead of 0.2
J = {p.GetNetname(): P(p.GetPosition()) for p in fp('J101').Pads()}
def cell(u):
    f = fp(f'U{u}05'); s = 1 if f.IsFlipped() else -1; X0, Y0 = P(f.GetPosition()); own, inn = ('B.Cu', 'In6.Cu') if s > 0 else ('F.Cu', 'In1.Cu')
    G = lambda x, y: (X0 + s * x, Y0 + y); loc = lambda q: ((q[0] - X0) * s, q[1] - Y0)
    line, conn = (short(next(p.GetNetname() for p in f.Pads() if p.GetNumber() == n)) for n in ('13', '15')); cx, cy = loc(J['/Channels/' + line])
    for t in list(b.GetTracks()):
        n = short(t.GetNetname()); p, e = loc(P(t.GetStart())), loc(P(t.GetEnd()))
        if n == line: off(t)
        elif n == conn and (t.Type() == VT and near(p, (.25, 1.46)) or t.Type() != VT and L(t.GetLayer()) == inn and max(abs(p[1] - 1.46), abs(e[1] - 1.46)) < .01): off(t)
        elif n == 'GND' and t.Type() != VT and L(t.GetLayer()) == own and t.GetWidth() == 100000 and any(math.dist(P(t.GetStart()), at(f'C{u}{c}.2')) < .6 for c in (15, 17, 19)): off(t)
    T = lambda R, *q: track(line, own, [G(*v) for v in q], .2, R)
    left = min(cx, -.75); R = .25
    c = .4 if cx > -.75 else min(.4, (-.75 - cx) / 2)                                          # the first corner: clear of the pad of pin 16 and of the joint beside it
    T((c, .4), (left, cy if cx < -.75 else 1.46), (left, Y), (2.91, Y), (2.91, .9))              # the bar and its two ends
    if cx < -.75: T(0, (-.75, 1.46), (-.75, Y))
    else: T(0, (cx, Y), (cx, cy))
    T(0, (.75, 1.46), (.75, Y))
    joints = [(.75, -1)] + ([(-.75, -1)] if cx < -.75 else [(cx, 1)])
    for x, d in joints:                                                                         # both sides of every joint rounded
        for k in (-1, 1):
            room = x - left - c if k < 0 else 2.51 - x
            if room > .1: r = min(R, room); T(r, (x + k * r, Y), (x, Y), (x, Y + d * r))
for u in range(7, 23): cell(u)
done(sys.argv[2])
