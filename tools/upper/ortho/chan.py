#!/usr/bin/env python3
"""chan.py IN OUT : the same lines at right angles in all 16 channels (30.12.2026, asked by the project manager).
Courses as data for CH8 (front, In1); CH9..15 are 16 mm further, CH0..7 the mirror about x = 30.825 (back, In6).
Each course takes its net from the pad or via at its first point; what is wiped: tracks of that net on that layer that lie wholly in the box."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import slot_bus, lay, pcbnew; from lay import *; PT = lay.P
AX = 30.825
C = [  # layer, width, radius, box, points
    ('In1', .1, .25, (34, 49.7, 37, 71.05), [(35.875, 49.767), (35.875, 66.0), (34.925, 66.0), (34.925, 71.004)]),                               # RNG3
    ('In1', .1, .25, (34, 49.7, 37, 71.35), [(36.375, 49.767), (36.375, 52.25), (36.175, 52.45), (36.175, 66.3), (35.225, 66.3), (35.225, 71.304)]),   # RNG2
    ('In1', .1, .25, (34, 49.7, 37, 71.65), [(36.875, 49.767), (36.875, 52.2), (36.475, 52.6), (36.475, 66.6), (35.525, 66.6), (35.525, 71.604)]),      # RNG1
    ('In1', .1, .25, (34, 49.95, 37.5, 71.95), [(37.26, 50.0), (37.26, 52.265), (36.775, 52.75), (36.775, 66.9), (35.825, 66.9), (35.825, 71.904)]),  # BLEED
    ('In1', .1, .25, (34, 48.8, 37.9, 72.25), [(35.375, 49.767), (35.375, 48.85), (37.78, 48.85), (37.78, 50.33), (37.56, 50.55), (37.56, 52.415), (37.075, 52.9), (37.075, 67.2), (36.125, 67.2), (36.125, 72.204)]),  # CONN
    ('In1', .1, .25, (36.8, 50.8, 38, 73.2), [(37.96, 50.9), (37.96, 52.45), (37.525, 52.885), (37.525, 73.11), (36.975, 73.11)]),                 # FAST
    ('In1', .1, .25, (34, 72, 37, 77.2), [(36.975, 72.09), (36.425, 72.09), (36.425, 76.957), (34.425, 76.957)]),
    ('In1', .1, .25, (29, 66.4, 34.6, 71.2), [(29.332, 66.53), (29.332, 67.3), (33.2, 67.3), (33.2, 71.03), (34.455, 71.03)]),
    ('In1', .1, .2, (28.3, 67.7, 32, 69), [(28.45, 67.85), (28.45, 68.18), (31.907, 68.18), (31.907, 68.8)]),                                    # VSET
    ('F', .2, .3, (27.2, 66.4, 28.6, 68), [(27.375, 66.53), (27.375, 67.85), (28.45, 67.85)]),
    ('In1', .2, .4, (25.2, 69.6, 30.2, 74.3), [(25.325, 71.3), (25.325, 69.75), (28.45, 69.75)]),                                                 # OUT
    ('In1', .2, .4, None, [(28.45, 69.75), (29.1, 69.75), (29.1, 72.0), (30.075, 72.0), (30.075, 74.243)]),
    ('In1', .2, .3, (29.7, 70.8, 30.7, 74.3), [(29.805, 70.85), (29.805, 71.55), (30.575, 71.55), (30.575, 74.243)]),                             # +15V
    ('In1', .1, .25, (29.3, 74.7, 32.33, 75.5), [(29.367, 75.45), (30.7, 75.45), (30.7, 74.75), (32.325, 74.75)]),
    ('In1', .1, .25, (29.3, 75.9, 32.93, 76.5), [(29.367, 75.95), (30.3, 75.95), (30.3, 76.45), (32.925, 76.45)]),
    ('In1', .1, .2, (25.2, 76.9, 25.9, 84.05), [(25.325, 76.957), (25.325, 77.5), (25.775, 77.5), (25.775, 84.0)]),                              # FB
    ('In1', .1, .4, (28.4, 82, 32.8, 83.8), [(32.282, 82.05), (32.282, 83.7), (28.491, 83.7)]),                                                 # F
    ('In1', .1, .3, (23.4, 72.2, 24.44, 73.45), [(24.425, 72.234), (24.425, 72.9), (23.585, 72.9), (23.585, 73.406)]),                           # SENSE
    ('F', .2, .12, (30.5, 75.6, 30.9, 77.2), [(30.575, 77.157), (30.575, 75.7), (30.825, 75.7)]),                                                # -15V of U#04
]
_n = lay.netof; lay.netof = lambda n: b.FindNet(n) or _n(n)          # full names: VSET of sixteen channels share the short one
if __name__ == '__main__':
    b = load(sys.argv[1]); I = {}; bad = 0
    for o in list(b.GetPads()) + [t for t in b.GetTracks() if t.Type() == VT]: I.setdefault((round(o.GetPosition().x / 1e4), round(o.GetPosition().y / 1e4)), []).append(o)
    TR = [t for t in b.GetTracks() if t.Type() != VT]; gone = set()
    for col in range(8):
        for back in (0, 1):
            T = lambda q: (round((2 * AX - q[0] if back else q[0]) + 16 * col, 4), q[1]); lay_of = lambda l: ({'F': 'B', 'In1': 'In6'}[l] if back else l) + '.Cu'
            for l, w, r, box, pts in C:
                l = lay_of(l); q = [T(p) for p in pts]; net = None
                for p in q:
                    for o in (o for dx in (-1, 0, 1) for dy in (-1, 0, 1) for o in I.get((round(p[0] * 100) + dx, round(p[1] * 100) + dy), ())):
                        if o.IsOnLayer(b.GetLayerID(l)): net = o.GetNetname()
                    if net: break
                if not net:
                    t = next((t for t in TR if L(t.GetLayer()) == l and t.HitTest(V(q[0]))), None); net = t and t.GetNetname()
                if not net: print('no net', col, back, l, pts[0]); bad += 1; continue
                k = 0
                if box:
                    x0, x1 = sorted((T((box[0], 0))[0], T((box[2], 0))[0]))
                    for t in TR:
                        if id(t) in gone or t.GetNetname() != net or L(t.GetLayer()) != l: continue
                        if all(x0 <= z[0] <= x1 and box[1] <= z[1] <= box[3] for z in (PT(t.GetStart()), PT(t.GetEnd()))): off(t); gone.add(id(t)); k += 1
                R = []
                for a, c, d in zip(q, q[1:], q[2:]):                       # the largest arc that fits, 45 degrees softer
                    m = min(math.dist(a, c) - (0 if a == q[0] else .5 * math.dist(a, c)), math.dist(c, d) - (0 if d == q[-1] else .5 * math.dist(c, d))) * .98; R.append(min(r, m) if abs(a[0] - d[0]) and (a[0] == c[0] or a[1] == c[1]) and (c[0] == d[0] or c[1] == d[1]) else min(r * 1.6, m * 2.2))
                track(net, l, q, w, R)
                if col == 0: print(l, short(net), 'wiped', k)
    print('courses', 16 * len(C), 'without a net', bad); done(sys.argv[2])
