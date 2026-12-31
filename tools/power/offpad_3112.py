"""Power card: no via stands in a pad or against it (user, 31.12.2026). Every through via whose ring is closer than 0.1 mm to a pad of its own net moves away until 0.15 mm of solder mask lie between them;
its track is drawn again, straight from the pad. The heat vias under U101, U201, U203 and U303 stay: they carry the heat of the chips.

PYTHONPATH=<venv with shapely> /usr/bin/python3 tools/power/offpad_3112.py board.kicad_pcb"""
import collections
import math
import sys

import pcbnew
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

HEAT = {("U101", "25"), ("U101", ""), ("U201", "31"), ("U201", ""), ("U203", "31"), ("U203", ""), ("U303", "9"), ("U303", "")}
b = pcbnew.LoadBoard(sys.argv[1]); mm = 1e6; CU = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]; NEAR, WANT, CLR = .0995, .15, .25
P = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(round(x, 4)), pcbnew.FromMM(round(y, 4)))


def poly(ps):
    return unary_union([Polygon([(o.CPoint(k).x / mm, o.CPoint(k).y / mm) for k in range(o.PointCount())], [[(h.CPoint(k).x / mm, h.CPoint(k).y / mm) for k in range(h.PointCount())] for h in (ps.Hole(i, j) for j in range(ps.HoleCount(i)))]).buffer(0)
                        for i in range(ps.OutlineCount()) for o in (ps.Outline(i),)]) if ps.OutlineCount() else Polygon()


def shape(t, l):
    s = pcbnew.SHAPE_POLY_SET(); t.TransformShapeToPolygon(s, l, 0, 2000, pcbnew.ERROR_OUTSIDE); return poly(s)


pads, solid = [], []                                                                   # solid: (net, layer, copper) of pads and tracks; vias apart, they move
for f in b.GetFootprints():
    for p in f.Pads():
        for l in CU:
            if p.IsOnLayer(l):
                g = shape(p, l); solid.append((p.GetNetname(), l, g, None))
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and (f.GetReference(), p.GetNumber()) not in HEAT and f.GetReference() != "J101":
                    pads.append((f.GetReference() + "." + p.GetNumber(), p.GetNetname(), l, g, (p.GetPosition().x / mm, p.GetPosition().y / mm)))
        if p.GetDrillSize().x:
            solid += [(None if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH else p.GetNetname(), l, Point(p.GetPosition().x / mm, p.GetPosition().y / mm).buffer(p.GetDrillSize().x / 2 / mm), None) for l in CU]
tracks = [t for t in b.GetTracks() if t.Type() != pcbnew.PCB_VIA_T]; vias = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
solid += [(t.GetNetname(), t.GetLayer(), shape(t, t.GetLayer()), t.m_Uuid.AsString()) for t in tracks]
tree = STRtree([s[2] for s in solid]); at = {v.m_Uuid.AsString(): (v.GetPosition().x / mm, v.GetPosition().y / mm, v.GetNetname()) for v in vias}
fill = collections.defaultdict(list); keep = [poly(z.Outline()) for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]
for z in b.Zones():
    if not z.GetIsRuleArea():
        for l in CU:
            if z.IsOnLayer(l):
                fill[z.GetNetname(), l].append(poly(z.GetFilledPolysList(l)))
fill = {k: unary_union(v) for k, v in fill.items()}
E = poly(next(s for s in [pcbnew.SHAPE_POLY_SET()] if b.GetBoardPolygonOutlines(s, True) or True)).buffer(-.62)
parts = lambda g: [p for p in getattr(g, "geoms", [g]) if p.area > .05]
core = [(n, p) for (n, l), g in fill.items() if n != "GND" and l in (pcbnew.F_Cu, pcbnew.B_Cu) for p in parts(g.buffer(-.4))]
ends = collections.defaultdict(list)
for t in tracks:
    for q in (t.GetStart(), t.GetEnd()):
        ends[t.GetNetname(), round(q.x / mm, 3), round(q.y / mm, 3)].append(t)
gap = lambda net, q: min(((g.distance(Point(q)) or -1e-9) - .3, n, l, g, c) for n, m, l, g, c in pads if m == net)
moved, left, dropped = [], [], []; RING = sorted(((i, j) for i in range(-52, 53) for j in range(-52, 53) if math.hypot(i, j) <= 52), key=lambda p: math.hypot(*p))


def free(net, me, q, legs, gone):
    """may a via of this net stand at q with these new pieces of track?"""
    c = Point(q); ring = c.buffer(.3)
    if not E.contains(c) or any(k.intersects(ring) for k in keep):
        return False
    for i in tree.query(ring.buffer(CLR)):
        n, l, g, u = solid[i]
        if n != net and u not in gone and g.distance(ring) < CLR - .001:
            return False
    for g in core:                                                                     # no cut through the area of another supply: everywhere at least 0.8 mm of it stay together
        if g[0] != net and g[1].distance(c) < .95 and len(parts(g[1].difference(c.buffer(.95)))) > 1:
            return False
    for u, (x, y, n) in at.items():
        d = math.hypot(x - q[0], y - q[1])
        if u != me and d < (.649 if n == net else .849):
            return False
    for l, g in legs:
        if any(solid[i][0] != net and solid[i][1] == l and solid[i][2].distance(g) < CLR - .001 for i in tree.query(g.buffer(CLR))) or any(n != net and Point(x, y).distance(g) < .3 + CLR - .001 for x, y, n in at.values()):
            return False
    return True


todo = sorted((gap(v.GetNetname(), at[v.m_Uuid.AsString()][:2])[0], v.m_Uuid.AsString(), v) for v in vias if any(m == v.GetNetname() for _, m, *_ in pads))
for g0, me, v in [t for t in todo if t[0] < NEAR and at[t[1]][:2] != (104.05, 64.675)]:           # that one was fitted between C326 and C327 by hand, 0.08 mm from C327
    x, y, net = at[me]; T = ends.get((net, round(x, 3), round(y, 3)), []); near = [p for p in pads if p[1] == net and p[3].distance(Point(x, y)) < .3 + NEAR]
    stub = [t for t in T if t.GetClass() == "PCB_TRACK" and any(p[3].distance(Point((t.GetEnd() if abs(t.GetStart().x / mm - x) < .002 and abs(t.GetStart().y / mm - y) < .002 else t.GetStart()).x / mm, (t.GetEnd() if abs(t.GetStart().x / mm - x) < .002 and abs(t.GetStart().y / mm - y) < .002 else t.GetStart()).y / mm)) < .001 for p in near)]
    other = [t for t in T if t not in stub]; best = []
    planes = [l for l in CU if (net, l) in fill and fill[net, l].distance(Point(x, y)) < .31 and l in (pcbnew.In1_Cu, pcbnew.In2_Cu)]
    if other:
        left.append((net, x, y, round(g0, 3), "tracks go on from it: " + ", ".join(t.GetClass() + b.GetLayerName(t.GetLayer()) for t in other))); continue
    here = Point(x, y).buffer(3.4); own = [(p[3], p[2]) for p in pads if p[1] == net and p[3].distance(Point(x, y)) < 3.4]     # only what is near counts
    deep = [fill[net, l].intersection(here).buffer(.31) for l in planes]; top = {l: fill[net, l].intersection(here).buffer(.01) for l in (pcbnew.F_Cu, pcbnew.B_Cu) if (net, l) in fill}
    w = stub[0].GetWidth() / mm if stub else .48 if min(min(p[3].bounds[2] - p[3].bounds[0], p[3].bounds[3] - p[3].bounds[1]) for p in near) > 1 else .2; h = w / 2 + .02; gone = {t.m_Uuid.AsString() for t in stub}
    for i, j in RING:
        q = (round(x + i * .05, 4), round(y + j * .05, 4)); d = math.hypot(i, j) * .05; c = Point(q)
        if best and d > best[0][0]:
            break
        if any(g.distance(c) < .3 + WANT - .001 for g, _ in own) or not all(f.contains(c) for f in deep):
            continue
        legs, extra = [], []
        for p in near:                                                                 # a straight track from every pad it served
            X0, Y0, X1, Y1 = p[3].bounds; a = (q[0], p[4][1]) if X0 + h <= q[0] <= X1 - h else (p[4][0], q[1]) if Y0 + h <= q[1] <= Y1 - h else None
            inside = net != "GND" and p[2] in top and top[p[2]].contains(c.buffer(.3))
            if a:
                legs.append((p[2], LineString([a, q]).buffer(w / 2))); extra.append((p[2], a, w)); d += .3 * (abs(a[0] - p[4][0]) + abs(a[1] - p[4][1]))
            elif not inside:
                d += 5 if len(near) == 1 else 1
        if (extra or net != "GND" and all(p[2] in top and top[p[2]].contains(c.buffer(.3)) for p in near)) and (not best or d < best[0][0]) and free(net, me, q, legs, gone):
            best = [(d, q, legs, extra)]
    for d, q, legs, extra in best:
        v.SetPosition(P(*q)); at[me] = (*q, net); moved.append((net, x, y, *q, [p[0] for p in near]))
        for t in stub:
            b.Delete(t)
        for l, a, w in extra:
            t = pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*q)); t.SetWidth(pcbnew.FromMM(w)); t.SetLayer(l); t.SetNet(b.FindNet(net)); b.Add(t)
        i0 = len(solid); solid += [(net, l, g, None) for l, g in legs]
        if legs:
            tree = STRtree([s[2] for s in solid])
        break
    else:
        more = [n for u, (X, Y, m) in at.items() if u != me and m == net and all(p[3].distance(Point(X, Y)) < 1.3 for p in near) for n in (u,)]
        if "U301.24" in [p[0] for p in near] or len(more) < 1:
            left.append((net, x, y, round(g0, 3), "stays", [p[0] for p in near], len(more))); continue
        for t in stub:
            b.Delete(t)
        b.Delete(v); del at[me]; dropped.append((net, x, y, [p[0] for p in near], len(more)))
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(sys.argv[1])
print("moved", len(moved), "longest", max((round(math.hypot(m[3] - m[1], m[4] - m[2]), 2) for m in moved), default=0)); print("dropped, others stand near", len(dropped)); [print(" ", *t) for t in dropped]; print("left", len(left)); [print(" ", *t) for t in left]
if len(sys.argv) > 2:
    [print(" ", m[0], (round(m[1], 2), round(m[2], 2)), "->", m[3:5], m[5]) for m in moved]
