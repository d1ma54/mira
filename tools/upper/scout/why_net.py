#!/usr/bin/env python3
"""why_net.py board.kicad_pcb <net regex> : why a net cannot be joined - from every piece of the net a flood fill over five layers
(same rules as the router) shows how far the piece can reach and what closes it in."""
import sys, re, math
sys.path.insert(0, '/home/dima54/Projects/mira/tools/upper')
import numpy as np, pcbnew
from collections import deque
from gridroute import *
import gridroute
from netjoin import Joiner, LAYS, LI, F, I1, I4, I6, B
gridroute.M = 0.004
b = pcbnew.LoadBoard(sys.argv[1]); it = Items(b); J = Joiner(b, it)
for net in [n for n in map(str, b.GetNetsByName()) if re.search(sys.argv[2], n)]:
    ps = J.pieces(net); print(net.split('/')[-1], 'pieces', len(ps))
    for p in ps:
        pts = [(q[0], q[1]) for q in p[1]] + [(s[0], s[1]) for s in p[0]] + [(s[2], s[3]) for s in p[0]]
        cx = sum(q[0] for q in pts) / len(pts); cy = min(q[1] for q in pts)
        W = Win(cx - 6, max(29, cy - 8), cx + 6, min(47.3, cy + 4), cx - 6, max(29, cy - 8))
        T, Vm, Mi = masks(it, W, net, LAYS, micro=[(F, I1), (B, I6)], via=True)
        X = W.X[None, :]; Y = W.Y[:, None]
        for x, ye, lay, ln in J.lanes:
            if ln != net: T[lay] = T[lay] | ((np.abs(X - x) < 0.31) & (Y < ye + 0.01) & (Y > ye - 2.6)); Vm = Vm | ((np.abs(X - x) < 0.66) & (Y < ye + 0.01) & (Y > ye - 2.6))
        bl = [T[l] for l in LAYS]; seen = [np.zeros((W.ny, W.nx), bool) for _ in LAYS]; dq = deque()
        src = [np.zeros((W.ny, W.nx), bool) for _ in LAYS]
        for xa, ya, xb, yb, l in p[0]: W.seg(src[LI[l]], xa, ya, xb, yb, 0.03)
        for x, y, ls in p[1]:
            for l in ls: W.seg(src[LI[l]], x, y, x, y, 0.03)
        for li in range(5):
            for iy, ix in zip(*np.nonzero(src[li] & ~bl[li])): seen[li][iy, ix] = True; dq.append((li, ix, iy))
        tr = [(0, 1, Mi[(F, I1)]), (4, 3, Mi[(B, I6)])] + [(i, j, Vm) for i in range(5) for j in range(i + 1, 5)]
        nvia = 0
        while dq:
            li, ix, iy = dq.popleft()
            for dx, dy in DIRS:
                jx, jy = ix + dx, iy + dy
                if 0 <= jx < W.nx and 0 <= jy < W.ny and not bl[li][jy, jx] and not seen[li][jy, jx]: seen[li][jy, jx] = True; dq.append((li, jx, jy))
            for la, lb, m in tr:
                o = lb if la == li else la if lb == li else None
                if o is not None and not m[iy, ix] and not bl[o][iy, ix] and not seen[o][iy, ix]:
                    seen[o][iy, ix] = True; dq.append((o, ix, iy)); nvia += m is Vm
        what = 'pads ' + ' '.join('(%.1f,%.1f)' % (q[0], q[1]) for q in p[1][:3]) if p[1] else 'copper'
        out = []
        for li, l in enumerate(LAYS):
            ys, xs = np.nonzero(seen[li])
            if len(xs): out.append('%s %d nodes x %.1f-%.1f y %.1f-%.1f' % (b.GetLayerName(l)[:3], len(xs), W.X[xs.min()], W.X[xs.max()], W.Y[ys.min()], W.Y[ys.max()]))
        edge = any(seen[li][0, :].any() or seen[li][:, 0].any() or seen[li][:, -1].any() for li in range(5))
        print('   piece at (%.1f, %.1f) %s: %s | %s' % (cx, cy, what, 'OPEN (reaches the window edge)' if edge else 'CLOSED IN', '; '.join(out)))
