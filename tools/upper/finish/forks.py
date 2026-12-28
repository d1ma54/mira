#!/usr/bin/env python3
"""forks.py BOARD [OUT.json] : forks (28.12.2026): two arcs that leave one straight track at the same point to opposite sides, with no straight track across between
their far ends. The way from side to side then dips into the branch. A proper T has the straight track across, a straight branch and an arc in each corner."""
import sys, math, json, collections, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); P = lambda v: (v.x / 1e6, v.y / 1e6); AR = pcbnew.PCB_ARC_T; by = collections.defaultdict(list); out = []
for t in b.GetTracks():
    if t.Type() != pcbnew.PCB_VIA_T: by[t.GetNetCode(), t.GetLayer()].append(t.Cast())
def leave(t, p):
    c, m = P(t.GetCenter()), P(t.GetMid()); d = (-(p[1] - c[1]), p[0] - c[0]); d = d if d[0] * (m[0] - p[0]) + d[1] * (m[1] - p[1]) > 0 else (-d[0], -d[1]); L = math.hypot(*d); return (d[0] / L, d[1] / L)
for (n, l), I in by.items():
    A = [(t, e, f) for t in I if t.Type() == AR and t.GetLength() > 80000 for e, f in ((P(t.GetStart()), P(t.GetEnd())), (P(t.GetEnd()), P(t.GetStart())))]
    G = collections.defaultdict(list); [G[int(e[0]), int(e[1])].append((t, e, f)) for t, e, f in A]
    for t, e, f in A:
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                for t2, e2, f2 in G.get((int(e[0]) + i, int(e[1]) + j), ()):
                    if id(t2) <= id(t) or math.dist(e, e2) > .06: continue
                    u, v = leave(t, e), leave(t2, e2)
                    if u[0] * v[0] + u[1] * v[1] < .97: continue
                    s1, s2 = [u[0] * (g[1] - h[1]) - u[1] * (g[0] - h[0]) for g, h in ((f, e), (f2, e2))]          # sideways: opposite signs = a fork
                    if s1 * s2 >= -.0004: continue
                    g1, g2 = leave(t, f), leave(t2, f2)
                    if g1[0] * g2[0] + g1[1] * g2[1] > -.9: continue             # the two sides part at an angle: a plain split, filled in the middle
                    m = pcbnew.VECTOR2I(round((f[0] + f2[0]) * 5e5), round((f[1] + f2[1]) * 5e5)); q = pcbnew.VECTOR2I(round((e[0] + m.x / 1e6) * 5e5), round((e[1] + m.y / 1e6) * 5e5))
                    across = any(o.HitTest(m) for o in I if o.Type() != AR); stem = any(o.HitTest(q) for o in I)
                    if across and stem: continue
                    out.append(dict(net=t.GetNetname().split('/')[-1], layer=b.GetLayerName(l), x=round(e[0], 3), y=round(e[1], 3), ends=[[round(x, 3) for x in f], [round(x, 3) for x in f2]], r=[round(x.GetRadius() / 1e6, 2) for x in (t, t2)], w=t.GetWidth() / 1e6, across=across, stem=stem, dir=round(math.degrees(math.atan2(u[1], u[0])))))
json.dump(out, open(sys.argv[2], 'w')) if len(sys.argv) > 2 else None
print('forks', len(out)); [print('  ', *o.values()) for o in out[:40]]
