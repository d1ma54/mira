#!/usr/bin/env python3
"""adj_fork_2812.py IN OUT : three joints left by round_tees_2812.py (28.12.2026, the first one seen by the project manager).
1) U106 ADJ on In1: the branch to R121 was a fork of two R .8 arcs with nothing straight between them. Now a T: the line goes straight through at y 40.305,
   the branch comes down from it, equal arcs in both corners. 2) C210: arcs .16 wide ended on a .1 track, now .1. 3) D410-K2 at C461, C463: C463 moved .14 mm left
   under C461, the line runs straight from pad to pad and the way to the right leaves it by a T; its ground follows."""
import sys, math, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); V = lambda x, y: pcbnew.VECTOR2I(round(x * 1e6), round(y * 1e6)); KEEP = []; P = lambda v: (v.x / 1e6, v.y / 1e6)
def net(n, l): return [t for t in b.GetTracks() if t.GetNetname() == n and t.GetClass() != 'PCB_VIA' and b.GetLayerName(t.GetLayer()) == l]
def find(n, l, q):
    c = [t for t in net(n, l) if min(max(abs(x - y) for x, y in zip(P(s) + P(e), q)) for s, e in ((t.GetStart(), t.GetEnd()), (t.GetEnd(), t.GetStart()))) < .001]
    if len(c) != 1: sys.exit(f'{n} {l}: {len(c)} tracks at {q}')
    return c[0]
def drop(n, l, *Q):
    for q in Q: t = find(n, l, q); b.Remove(t); KEEP.append(t)
def track(n, l, w, *q): t = pcbnew.PCB_TRACK(b); t.SetStart(V(*q[:2])); t.SetEnd(V(*q[2:])); t.SetWidth(round(w * 1e6)); t.SetLayer(b.GetLayerID(l)); t.SetNet(b.FindNet(n)); b.Add(t)
def arc(n, l, w, C, a1, a2, r):          # tangent to the two directions (degrees, y down) from corner C
    u, v = [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in (a1, a2)]; phi = math.acos(u[0] * v[0] + u[1] * v[1]); k = r / math.tan(phi / 2); m = (u[0] + v[0], u[1] + v[1]); L = math.hypot(*m); d = r / math.sin(phi / 2) - r
    a = pcbnew.PCB_ARC(b); a.SetStart(V(C[0] + u[0] * k, C[1] + u[1] * k)); a.SetMid(V(C[0] + m[0] / L * d, C[1] + m[1] / L * d)); a.SetEnd(V(C[0] + v[0] * k, C[1] + v[1] * k)); a.SetWidth(round(w * 1e6)); a.SetLayer(b.GetLayerID(l)); a.SetNet(b.FindNet(n)); b.Add(a)
N = 'Net-(U106-ADJ)'
drop(N, 'In1.Cu', (144.062, 40.305, 143.262, 41.105), (142.462, 40.305, 143.262, 41.105), (144.875, 40.305, 144.062, 40.305), (140.96, 40.305, 142.462, 40.305), (143.262, 41.105, 143.262, 42.045))
track(N, 'In1.Cu', .21, 140.96, 40.305, 144.875, 40.305); track(N, 'In1.Cu', .21, 143.262, 40.305, 143.262, 42.045); [arc(N, 'In1.Cu', .21, (143.262, 40.305), a, 90, .525) for a in (0, 180)]
for q in ((85.3078, 33.9672, 85.425, 33.6843), (85.5907, 33.85, 85.3078, 33.9672)): find('Net-(C210-Pad1)', 'B.Cu', q).SetWidth(100000)
N = 'Net-(D410-K2)'; f = b.FindFootprintByReference('C463'); q = f.GetPosition(); f.SetPosition(pcbnew.VECTOR2I(q.x - 140000, q.y))
drop(N, 'B.Cu', (59.75, 41.15, 64.7929, 41.15), (59.75, 41.15, 60.1, 41.15), (59.73, 40.25, 59.75, 40.25), (59.85, 41.55, 59.85, 41.7), (59.87, 41.15, 59.87, 41.7), (59.75, 40.25, 59.75, 41.15), (59.75, 40.9, 60.0, 41.15), (59.87, 41.2676, 59.7524, 41.15), (59.9876, 41.15, 59.87, 41.2676), (59.75, 40.25, 58.2, 38.7))
track(N, 'B.Cu', .1, 59.73, 40.25, 59.73, 41.555); track(N, 'B.Cu', .1, 59.73, 41.15, 64.7929, 41.15); track(N, 'B.Cu', .1, 58.2, 38.7, 59.73, 40.23); track(N, 'B.Cu', .1, 59.73, 40.23, 59.73, 40.25); [arc(N, 'B.Cu', .1, (59.73, 41.15), 0, a, .25) for a in (270, 90)]
drop('GND', 'B.Cu', (59.225, 41.55, 59.225, 40.7571), (59.23, 41.555, 59.225, 41.55), (59.225, 40.7571, 59.0786, 40.4036), (59.0786, 40.4036, 59.025, 40.35), (58.225, 40.35, 59.025, 40.35))
track('GND', 'B.Cu', .1, 58.225, 40.35, 58.79, 40.35); arc('GND', 'B.Cu', .1, (59.09, 40.35), 180, 90, .3); track('GND', 'B.Cu', .1, 59.09, 40.65, 59.09, 41.555)
old = [z for z in b.Zones() if z.IsTeardropArea() and z.IsOnLayer(pcbnew.B_Cu) and any(max(abs(x - y) for x, y in zip(P(z.Outline().BBox().GetCenter()), c)) < .03 for c in ((58.795, 40.35), (59.22, 41.32), (59.75, 40.48), (59.87, 41.32)))]
if len(old) != 4: sys.exit(f'teardrops at C461, C463: {len(old)}')
for z in old: b.Remove(z); KEEP.append(z)          # drops_silk.py --in makes the new ones
b.Save(sys.argv[2])
