#!/usr/bin/env python3
"""round45_2912.py IN OUT TEES.json : rounds the bare corners of slanting T-joints (45 and 135 degrees) from the list of tees.py; joints of three tracks away from pads and vias (29.12.2026)."""
import sys, json, math, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); V = lambda x, y: pcbnew.VECTOR2I(round(x * 1e6), round(y * 1e6)); n = 0
for j in json.load(open(sys.argv[3])):
    if j['at'] != 'free' or len(j['dirs']) != 3 or min(j['len']) < .3: continue
    C = (j['x'], j['y']); w = max(j['w']); D = sorted(j['dirs']); net = next(x for k, x in b.GetNetInfo().NetsByName().items() if str(k).split('/')[-1] == j['net'])
    for a, c in zip(D, D[1:] + [D[0] + 360]):
        t = c - a
        if round(t) == 45 and round(t) in j['corners'] and D == [0, 135, 180]:          # the straight piece to the left is .087 mm, then a diagonal goes up: the rounding lies between the two diagonals
            q = (C[0] - .0435, C[1] + .0435); s = .25; k = s / math.sqrt(2); o = pcbnew.PCB_ARC(b); o.SetStart(V(q[0] - k, q[1] + k)); o.SetEnd(V(q[0] - k, q[1] - k)); o.SetMid(V(q[0] - s * (math.sqrt(2) - 1), q[1]))
            o.SetWidth(round(w * 1e6)); o.SetLayer(b.GetLayerID(j['layer'])); o.SetNet(net); b.Add(o); n += 1; continue
        if round(t) not in j['corners'] or not 40 < t < 140 or 80 < t < 100: continue
        h = math.radians(t / 2); R = min(.9 * (w / 2 / math.sin(h) + w / 2) / (1 / math.sin(h) - 1), .3 * min(j['len']) * math.tan(h) * 2, 1.); s = R / math.tan(h)
        u = lambda g, k: V(C[0] + k * math.cos(math.radians(g)), C[1] + k * math.sin(math.radians(g))); o = pcbnew.PCB_ARC(b); m = u((a + c) / 2, R / math.sin(h) - R)
        o.SetStart(u(a, s)); o.SetMid(m); o.SetEnd(u(c, s)); o.SetWidth(round(w * 1e6)); o.SetLayer(b.GetLayerID(j['layer'])); o.SetNet(net); b.Add(o); n += 1; print(j['net'], j['layer'], C, 'corner', round(t), 'R %.2f' % R)
b.Save(sys.argv[2]); print('arcs', n)
