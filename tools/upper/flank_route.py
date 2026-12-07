#!/usr/bin/env python3
"""flank_route.py board.kicad_pcb [--dry] : lays DAC_A1_F, DAC_B8_F, DAC_A10_F and DAC_CLK12 again (taken out by flank_rip.py)
so that the lane ends of the scope driver outputs at x 83.50, 99.50, 101.05 (In6) keep a way north.
First a way north is found for each of those lane ends (lane layer + back side through a microvia, 2.5 mm) and kept as a
reservation (not written to the board), then the four lines are searched on two layers each with the board clearances."""
import sys, math
sys.path.insert(0, '/home/dima54/Projects/mira/tools/upper')
import numpy as np, pcbnew
from pairlib import round_path, emit
from gridroute import *
import gridroute
gridroute.M = 0.001      # the fanout lines lie at exact pitch (gap 0.200 / 0.100): no extra margin, the DRC is the judge
MM = pcbnew.FromMM; V2 = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
fn = sys.argv[1]; DRY = '--dry' in sys.argv
b = pcbnew.LoadBoard(fn); it = Items(b)
F, I1, I6, B = pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In6_Cu, pcbnew.B_Cu
full = lambda k: [n for n in map(str, b.GetNetsByName()) if n.endswith('/' + k) or n == k][0]
new_tracks = []; new_vias = []

def search(net, s, g, lays, change, win, ownc=0.2, goal_y=None, bend=0.3, viacost=1.5):
    """s, g: (x, y, layer index 0/1). change: 'thr' or (outer, inner). Returns [(layer, pts)], [(x, y)] or None"""
    W = Win(win[0], win[1], win[2], win[3], s[0], s[1])
    T, V, Mi = masks(it, W, net, lays, micro=[] if change == 'thr' else [change], via=change == 'thr', ownc=ownc)
    ch = V if change == 'thr' else Mi[change]
    if goal_y is None:
        gi = W.ij(g[0], g[1]); goal = lambda li, jx, jy, c: 0.0 if li == g[2] and abs(jx - gi[0]) <= 1 and abs(jy - gi[1]) <= 1 else None
        H = hmap_to(W, [g[:2]])
    else:
        goal = lambda li, jx, jy, c: 0.0 if W.Y[jy] < goal_y else None; H = None
    r = astar(W, [T[lays[0]], T[lays[1]]], (s[2],) + W.ij(s[0], s[1]), goal, H, layers=2, micro=ch, bend=bend, viacost=viacost, d0=8, limit=3000000)
    if not r:
        if '--why' in sys.argv:          # flood fill: where does the search stop
            from collections import deque
            bl = [T[lays[0]], T[lays[1]]]; s0 = (s[2],) + W.ij(s[0], s[1]); seen = {s0}; dq = deque([s0])
            print('   start blocked', bool(bl[s0[0]][s0[2], s0[1]]), end=' ')
            if goal_y is None: print('goal blocked', bool(bl[g[2]][gi[1], gi[0]]), end=' ')
            while dq:
                li, ix, iy = dq.popleft()
                for dx, dy in DIRS:
                    jx, jy = ix + dx, iy + dy
                    if 0 <= jx < W.nx and 0 <= jy < W.ny and not bl[li][jy, jx] and (li, jx, jy) not in seen: seen.add((li, jx, jy)); dq.append((li, jx, jy))
                if not ch[iy, ix] and not bl[1 - li][iy, ix] and (1 - li, ix, iy) not in seen: seen.add((1 - li, ix, iy)); dq.append((1 - li, ix, iy))
            for li in (0, 1):
                q = [(W.X[x], W.Y[y]) for l, x, y in seen if l == li]
                if q:
                    near = min(q, key=lambda z: math.dist(z, g[:2])) if goal_y is None else min(q, key=lambda z: z[1])
                    print('| %s reached %d nodes x %.2f-%.2f y %.2f-%.2f nearest to goal (%.2f, %.2f)' % (b.GetLayerName(lays[li])[:3], len(q), min(z[0] for z in q), max(z[0] for z in q), min(z[1] for z in q), max(z[1] for z in q), near[0], near[1]), end=' ')
            if net.endswith('B8_F'):
                for xx in (79.62, 79.57, 79.52, 79.47): print('\n   col %.2f' % xx, ''.join('X' if bl[1][W.ij(xx, 43.4 + k * 0.05)[1], W.ij(xx, 43.4 + k * 0.05)[0]] else ('o' if (1, ) + W.ij(xx, 43.4 + k * 0.05) in seen else '.') for k in range(20)), W.ox, W.oy, W.nx, W.ny, end='')
            print('| change sites reached', sum(1 for l, x, y in seen if not ch[y, x] and not bl[1 - l][y, x]) // 2)
        return None
    out = []; vs = []; runs = split_layers(r[1])
    for i, (li, nodes) in enumerate(runs):
        if i: vs.append(W.xy(nodes[0][1], nodes[0][2]))
        if len(nodes) > 1: out.append((lays[li], vertices(W, nodes)))
    if goal_y is None and out and math.dist(out[-1][1][-1], g[:2]) > 1e-6: out[-1][1].append(g[:2])     # last step inside the pad
    return out, vs, r[0]

def keep(net, res, change, write=True):
    for lay, pts in res[0]:
        it.add_track(pts, lay, net)
        if write: new_tracks.append((pts, lay, net))
    for x, y in res[1]:
        thr = change == 'thr'; it.add_via(x, y, net, thr, F if thr else change[0], B if thr else change[1])
        if write: new_vias.append((x, y, net, thr, None if thr else change[0], None if thr else change[1]))

ok = True
# ---- 1. reservations: a way north for the three output lane ends
for x, ye, key in ((83.5, 44.95, 'D422'), (101.05, 44.6, 'D511'), (99.5, 44.6, 'D510')):
    net = [a[6] for a in it.tr if key in a[6] and abs(a[0] - x) < 0.01][0]
    r = search(net, (x, ye, 0), None, [I6, B], (B, I6), (x - 4, ye - 3.2, x + 4, ye + 0.3), goal_y=ye - 2.5)
    print('reserve %.2f %s' % (x, key), 'cost %.1f' % r[2] if r else 'FAIL', [(b.GetLayerName(l)[:3], [(round(p[0], 2), round(p[1], 2)) for p in pts]) for l, pts in r[0]] if r else '')
    if r: keep(net, r, (B, I6), write=False)
    else: ok = False
# ---- 2. the four lines
JOBS = [('DAC_A1_F', (83.22, 43.80, 0), (82.62, 45.58, 1), [F, B], 'thr', (79.5, 41.0, 86.5, 46.0), 0.2),
        ('DAC_B8_F', (85.62, 43.80, 0), (73.78, 43.48, 0), [F, I1], (F, I1), (72.5, 40.5, 86.5, 45.2), 0.2),
        ('DAC_A10_F', (92.03, 43.00, 0), (100.67, 43.48, 1), [F, B], 'thr', (90.5, 39.0, 107.5, 45.2), 0.2),
        ('DAC_CLK12', (98.95, 44.60, 1), (96.33, 42.55, 0), [I6, I1], 'thr', (94.5, 39.5, 103.0, 44.65), 0.28)]
for key, s, g, lays, change, win, ownc in JOBS:
    net = full(key); r = search(net, s, g, lays, change, win, ownc)
    print(key, 'len+cost %.1f vias %s' % (r[2], r[1]) if r else 'FAIL', flush=True)
    if r: keep(net, r, change)
    else: ok = False
if DRY or not ok: sys.exit(0 if ok else 1)
for pts, layer, net in new_tracks:
    emit(b, round_path([(p[0], p[1], 0.15) for p in pts]), layer, b.FindNet(net), 0.1)
for x, y, net, thr, top, bot in new_vias:
    v = pcbnew.PCB_VIA(b); v.SetPosition(V2(x, y)); v.SetNet(b.FindNet(net))
    if thr: v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(F, B); v.SetWidth(F, MM(0.45)); v.SetDrill(MM(0.3))
    else: v.SetViaType(pcbnew.VIATYPE_MICROVIA); v.SetLayerPair(top, bot); v.SetWidth(top, MM(0.25)); v.SetDrill(MM(0.1))
    b.Add(v)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn)
