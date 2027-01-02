#!/usr/bin/env python3
"""capfirst.py BOARD [NET,NET…] : does the supply reach every chip through its capacitor? The pads of the capacitors are cut out of the copper of the net; what is left falls into pieces. When the piece
that holds the supply pin still reaches the source (the inner area, the output of the converter), the supply comes past the capacitor: BYPASS, with the vias it uses. Otherwise the capacitors that
stand in the way are named.        PYTHONPATH=<venv with shapely> /usr/bin/python3 tools/power/capfirst.py board.kicad_pcb"""
import sys, collections, pcbnew
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
from shapely import STRtree
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM; F, B, I2 = pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In2_Cu; CU = (F, I2, B); P = lambda v: (round(mm(v.x) - 20, 2), round(mm(v.y) - 50.05, 2)); N = {F: 'F', B: 'B', I2: '2'}
SUP = sys.argv[2].split(',') if len(sys.argv) > 2 else ['+3V3_AON', '+24V', '+5V', '+3V3', '+18V', '-18V', 'Net-(D102-K)', 'Net-(U303-VIN)', 'Net-(D104-K)']
SRC = {'Net-(D102-K)': 'U101', 'Net-(U303-VIN)': 'Q302', 'Net-(D104-K)': 'D104'}
def shp(s):
    o = []
    for i in range(s.OutlineCount()):
        q = [(mm(s.Outline(i).CPoint(k).x) - 20, mm(s.Outline(i).CPoint(k).y) - 50.05) for k in range(s.Outline(i).PointCount())]; h = [[(mm(s.Hole(i, j).CPoint(k).x) - 20, mm(s.Hole(i, j).CPoint(k).y) - 50.05) for k in range(s.Hole(i, j).PointCount())] for j in range(s.HoleCount(i))]
        if len(q) > 2: o.append(Polygon(q, h).buffer(0))
    return unary_union(o)
def poly(o, l):
    s = pcbnew.SHAPE_POLY_SET(); o.TransformShapeToPolygon(s, l, 0, 2000, pcbnew.ERROR_INSIDE); return shp(s)
tot = collections.Counter()
for net in SUP:
    pads = [(f.GetReference(), p) for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() == net]; T = [t for t in b.GetTracks() if t.GetNetname() == net]; V = [t for t in T if t.Type() == pcbnew.PCB_VIA_T]; comp = []
    for l in CU:
        cap = unary_union([poly(p, l) for r, p in pads if r[0] == 'C' and p.IsOnLayer(l)]); g = [poly(o, l) for o in T if o.IsOnLayer(l)] + [poly(p, l) for r, p in pads if r[0] != 'C' and p.IsOnLayer(l)] + [shp(z.GetFilledPolysList(l)) for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == net and z.IsOnLayer(l)]
        u = unary_union(g).buffer(.001); u = u.difference(cap.buffer(.004)) if not cap.is_empty else u; comp += [(l, q) for q in (u.geoms if hasattr(u, 'geoms') else [u]) if not q.is_empty and q.area > .002]
    if not comp: continue
    tree = STRtree([q for l, q in comp]); at = lambda l, x, y: [i for i in tree.query(Point(x, y)) if comp[i][0] == l and comp[i][1].intersects(Point(x, y))]
    up = list(range(len(comp)))
    def root(i):
        while up[i] != i: up[i] = up[up[i]]; i = up[i]
        return i
    link = []
    for v in V:
        c = P(v.GetPosition()); z = {i for l in CU for i in at(l, *c)}; z = list(z); link.append((c, z))
        for i in z[1:]: up[root(z[0])] = root(i)
    src = {root(i) for i, (l, q) in enumerate(comp) if l == I2 and q.area > 8}
    for r, p in pads:
        if net in SRC and r == SRC[net]: src |= {root(i) for l in CU if p.IsOnLayer(l) for i in at(l, *P(p.GetPosition()))}
    if not src: k = max(range(len(comp)), key=lambda i: comp[i][1].area); src = {root(k)}
    for r, p in sorted(pads, key=lambda z: z[0]):
        if r[0] != 'U' or r == SRC.get(net): continue
        l = F if p.IsOnLayer(F) else B; c = P(p.GetPosition()); me = at(l, *c)
        if not me: continue
        me = me[0]; q = comp[me][1]; near = sorted({f'{s}.{o.GetNumber()}' for s, o in pads if s[0] == 'C' and o.IsOnLayer(l) and poly(o, l).distance(q) < .02}); vs = [c2 for c2, z in link if me in z]
        if root(me) in src: tot['bypass'] += 1; print('BYPASS', net, f'{r}.{p.GetNumber()}', N[l], c, 'vias on the same copper', vs[:6], '| capacitors on it', near)
        else: tot['ok'] += 1; print('ok    ', net, f'{r}.{p.GetNumber()}', N[l], c, '| capacitors in the way', near, 'vias', vs)
print(dict(tot))
