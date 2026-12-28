#!/usr/bin/env python3
"""dupes.py BOARD [OUT] : tracks, arcs and vias lying exactly on another one of the same net, and straight tracks lying wholly inside a longer one of the same width.
With OUT the exact doubles are taken out and the board is saved there."""
import sys, math, collections, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); P = lambda v: (v.x, v.y); seen = {}; out = []; T = collections.defaultdict(list)
for t in sorted(b.GetTracks(), key=lambda t: t.m_Uuid.AsString()):
    via = t.GetClass() == 'PCB_VIA'
    k = (t.GetClass(), t.GetNetname(), (t.TopLayer(), t.BottomLayer(), P(t.GetPosition())) if via else (t.GetLayer(), t.GetWidth(), *sorted([P(t.GetStart()), P(t.GetEnd())]), P(t.GetMid()) if t.GetClass() == 'PCB_ARC' else 0))
    if k in seen: out.append(t); print('double', t.GetClass(), t.GetNetname().split('/')[-1], b.GetLayerName(t.GetLayer()), [round(v / 1e6, 3) for v in (*P(t.GetStart()), *P(t.GetEnd()))]); continue
    seen[k] = t
    if t.GetClass() == 'PCB_TRACK': T[t.GetNetname(), t.GetLayer()].append(t)
def on(p, a, c):
    L = math.dist(a, c); u = ((c[0] - a[0]) / L, (c[1] - a[1]) / L); s = (p[0] - a[0]) * u[0] + (p[1] - a[1]) * u[1]
    return -10 <= s <= L + 10 and abs((p[0] - a[0]) * u[1] - (p[1] - a[1]) * u[0]) < 1000
for (n, l), I in T.items():
    for t in I:
        for o in I:
            if o is not t and o.GetLength() > t.GetLength() > 100000 and on(P(t.GetStart()), P(o.GetStart()), P(o.GetEnd())) and on(P(t.GetEnd()), P(o.GetStart()), P(o.GetEnd())): print('inside', n.split('/')[-1], b.GetLayerName(l), [round(v / 1e6, 3) for v in (*P(t.GetStart()), *P(t.GetEnd()))], 'w', t.GetWidth() / 1e6, 'in', o.GetLength() / 1e6, 'w', o.GetWidth() / 1e6); break
print('doubles', len(out))
if len(sys.argv) > 2: [b.Remove(t) for t in out]; b.Save(sys.argv[2])
