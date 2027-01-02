#!/usr/bin/env python3
"""bridge.py BOARD.kicad_pcb [NET] : a supply that runs as an area on the inner layer is cut by the signals of this layer. Finds the pieces that hang apart (filled areas count) and prints the joints that lay.cpp has to add, as JSON for "bridge" in cfg_060.json:
the nearest two pads of every two pieces, as few joints as needed (01.01.2027)."""
import sys, json, collections, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); net = sys.argv[2] if len(sys.argv) > 2 else '+3V3_AON'; mm = pcbnew.ToMM; I2 = b.GetLayerID('In2.Cu'); code = b.FindNet(net).GetNetCode()
IT = [t for t in b.GetTracks() if t.GetNetCode() == code] + [p for p in b.GetPads() if p.GetNetCode() == code]; AR = []
for z in b.Zones():
    if z.GetIsRuleArea() or z.GetNetCode() != code: continue
    for l in z.GetLayerSet().Seq():
        f = z.GetFilledPolysList(l)
        for k in range(f.OutlineCount()):
            q = pcbnew.SHAPE_POLY_SET(f.Outline(k)); [q.AddHole(f.Hole(k, h)) for h in range(f.HoleCount(k))]; AR.append((l, q))
N = len(IT) + len(AR); up = list(range(N))
def root(i):
    while up[i] != i: up[i] = up[up[i]]; i = up[i]
    return i
LY = [l for l in b.GetEnabledLayers().CuStack()]; BB = [t.GetBoundingBox() for t in IT] + [q.BBox() for _, q in AR]
def shape(i, l): return IT[i].GetEffectiveShape(l) if i < len(IT) else AR[i - len(IT)][1]
def on(i, l): return IT[i].IsOnLayer(l) if i < len(IT) else AR[i - len(IT)][0] == l
for i in range(N):
    for j in range(i):
        if root(i) == root(j) or not BB[i].Intersects(BB[j]): continue
        for l in LY:
            if on(i, l) and on(j, l):
                a, c = (i, j) if i < len(IT) else (j, i)
                if c >= len(IT) and a >= len(IT): continue
                hit = shape(c, l).Collide(shape(a, l), 0) if c >= len(IT) else shape(a, l).Collide(shape(c, l), 0)
                if hit: up[root(i)] = root(j); break
G = collections.defaultdict(list)
for i, t in enumerate(IT):
    if isinstance(t, pcbnew.PAD) and t.GetNumber(): r = t.GetParentFootprint().GetReference() + '.' + t.GetNumber(); G[root(i)].append((mm(t.GetPosition().x), mm(t.GetPosition().y), r))
L = sorted(G.values(), key=len, reverse=True); done = [L[0]]; rest = L[1:]; out = []
print(len(L), 'pieces; the main one has', len(L[0]), 'pads', file=sys.stderr)
while rest:
    d, k, m, p, q = min((abs(p[0] - q[0]) + abs(p[1] - q[1]), k, m, p, q) for k, R in enumerate(rest) for m, D in enumerate(done) for p in R for q in D if not q[2].startswith('J101'))
    print('%-28s -> %-8s %.1f mm' % (' '.join(x[2] for x in rest[k])[:28], q[2], d), file=sys.stderr); out.append([net, p[2], q[2]]); done.append(rest.pop(k))
print(json.dumps(out))
