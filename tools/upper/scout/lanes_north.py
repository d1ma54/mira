#!/usr/bin/env python3
"""lanes_north.py board.kicad_pcb : can every lane end under the channels (In1 / In6, y 44.6) still leave to the north?
For each lane a path is searched on its layer and the outer layer above it (through a microvia) up to 2.5 mm north of its end."""
import sys
sys.path.insert(0, '/home/dima54/Projects/mira/tools/upper')
import pcbnew
from gridroute import *
b = pcbnew.LoadBoard(sys.argv[1]); it = Items(b)
F, I1, I6, B = pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In6_Cu, pcbnew.B_Cu
c = b.GetConnectivity(); ok = []; bad = []
for a in list(it.tr):
    if a[5] in (I1, I6) and abs(a[0] - a[2]) < 0.01 and 44.55 < min(a[1], a[3]) < 45.35 and max(a[1], a[3]) > 45.5:
        x, ye, lay, net = a[0], min(a[1], a[3]), a[5], a[6]
        # skip lanes that already continue from their top end
        if any((abs(t[0] - x) < 0.02 and abs(t[1] - ye) < 0.02 or abs(t[2] - x) < 0.02 and abs(t[3] - ye) < 0.02) and t is not a and t[6] == net for t in it.tr): continue
        if any(abs(v[0] - x) < 0.02 and abs(v[1] - ye) < 0.02 and v[5] == net for v in it.vi): continue
        outer = F if lay == I1 else B
        W = Win(x - 4, ye - 3.2, x + 4, ye + 0.3, x, ye)
        T, _, Mi = masks(it, W, net, [lay, outer], micro=[(outer, lay)], via=False)
        r = astar(W, [T[lay], T[outer]], (0,) + W.ij(x, ye), lambda li, jx, jy, g: 0.0 if W.Y[jy] < ye - 2.5 else None, layers=2, micro=Mi[(outer, lay)], d0=6)
        (ok if r else bad).append((round(x, 2), b.GetLayerName(lay)[:3], net.split('/')[-1]))
print('open lane ends', len(ok) + len(bad), 'can leave north', len(ok), 'blocked', len(bad))
for q in sorted(bad): print('  blocked', q)
