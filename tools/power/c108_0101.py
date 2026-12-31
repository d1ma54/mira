#!/usr/bin/env python3
"""c108_0101.py board.kicad_pcb : C108 (boot capacitor of U103) lies along the track from pin 1. Before it stood across: the track to its pad 1 made a wave and the SW track went around it (user, 01.01.2027).
Now pin 1 -> pad 1 is one straight line and SW comes from L101 with one corner. The joint at L101 gets its straight legs, without the small hole between the arcs. Helpers of capfirst_3112.py."""
import os
T = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'capfirst_3112.py')).read(); exec(T[:T.index('# U101 IN_SYS')])
CB, SW, Y, X = "Net-(U103-CB)", "Net-(U103-SW)", 69.9, 50.2
for t in [t for t in b.GetTracks() if t.GetNetname() == CB or t.GetNetname() == SW and max(t.GetStart().x, t.GetEnd().x) > mm(49.5)]: b.Delete(t)
f = b.FindFootprintByReference('C108'); f.SetPosition(P(X + .825, Y)); f.SetOrientationDegrees(180)
if f.FindPadByNumber('1').GetPosition().x > f.FindPadByNumber('2').GetPosition().x: f.SetOrientationDegrees(0)
q = f.FindPadByNumber('1').GetPosition(); assert abs(q.x - mm(X)) < 2000 and abs(q.y - mm(Y)) < 2000, (q.x, q.y)
for r, x, y, a in (('C108', 52.3, 71.35, 0), ('U103', 50.05, 72.45, 90)): t = b.FindFootprintByReference(r).Reference(); t.SetPosition(P(x, y)); t.SetTextAngleDegrees(a)
path(CB, B, [(48.288, Y), (X, Y)])
path(SW, B, [(49.4, 68.3), (49.4, 69.1)], w=.48); path(SW, B, [(48.6, 69.1), (49.4, 69.1)], w=.48)
path(SW, B, [(49.4, 69.1), (X + 1.65, 69.1), (X + 1.65, Y)], r=.3)
path(SW, B, [(49.4, 68.3), (49.4, 69.1), (50.2, 69.1)], r=.8)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(sys.argv[1], b); print('done')
