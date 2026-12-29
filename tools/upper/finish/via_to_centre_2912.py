#!/usr/bin/env python3
"""via_to_centre_2912.py IN OUT LOG.json [--skip FILE] : puts every via that stands on a pad beside its middle into the middle of the pad
(29.12.2026, asked by the project manager). The tracks that end at the via are led to the new place with 45 degree bends; a track that
only joined the via to its own pad goes away. A via moves only if every gap keeps its rule (or is not smaller than before). Vias on the
contacts of J101 stay: the middle of a contact slides in the slot. The through vias between the balls of U201 stay too.
--tails REFS.txt : also a via that stands BESIDE a pad on a short tail of its own (the line leads from the via to that pad only) goes into the pad and
the tail disappears; REFS.txt lists the parts, only pads with y < --ymax (default 46), --only NETS.txt: only these nets. Nothing else is touched then.
Afterwards: drops_silk.py with OUT.args, then the DRC. LOG lists what moved and why the rest did not."""
import sys, math, json, collections, pcbnew
sys.path.append('/home/dima54/Projects/mira-sandbox/third_party/venv/lib/python3.12/site-packages')
from shapely.geometry import Polygon, Point, LineString
from shapely.ops import unary_union
from shapely import prepare
b = pcbnew.LoadBoard(sys.argv[1]); VT, ARC = pcbnew.PCB_VIA_T, pcbnew.PCB_ARC_T; CU = list(b.GetEnabledLayers().CuStack()); L = b.GetLayerName; MICRO = pcbnew.VIATYPE_MICROVIA; KEEP = []
TAILS = set(open(sys.argv[sys.argv.index('--tails') + 1]).read().split()) if '--tails' in sys.argv else None; NETS = set(open(sys.argv[sys.argv.index('--only') + 1]).read().split()) if '--only' in sys.argv else None; YMAX = float(sys.argv[sys.argv.index('--ymax') + 1]) if '--ymax' in sys.argv else 46
SKIP = set(open(sys.argv[sys.argv.index('--skip') + 1]).read().split()) if '--skip' in sys.argv else set()
xy = lambda v: (v.x / 1e6, v.y / 1e6); IU = lambda q: pcbnew.VECTOR2I(round(q[0] * 1e6), round(q[1] * 1e6)); OUTER = (pcbnew.F_Cu, pcbnew.B_Cu)
def shape(o, l):
    s = pcbnew.SHAPE_POLY_SET(); o.TransformShapeToPolygon(s, l, 0, 2000, pcbnew.ERROR_INSIDE)
    q = [Polygon([xy(s.Outline(i).CPoint(k)) for k in range(s.Outline(i).PointCount())]).buffer(0) for i in range(s.OutlineCount()) if s.Outline(i).PointCount() > 2]
    return unary_union(q) if q else Polygon()
CLS = {}
def cls(n):
    if n not in CLS: f = b.FindNet(n); CLS[n] = str(f.GetNetClassName()) if f and n else ''
    return CLS[n]
def yard(u): q = b.FindFootprintByReference(u).GetCourtyard(pcbnew.F_CrtYd).BBox(); return Polygon([(q.GetLeft() / 1e6, q.GetTop() / 1e6), (q.GetRight() / 1e6, q.GetTop() / 1e6), (q.GetRight() / 1e6, q.GetBottom() / 1e6), (q.GetLeft() / 1e6, q.GetBottom() / 1e6)])
BGA, ADC = yard('U201'), [yard('U401'), yard('U501')]
class It:                                                  # one piece of copper on one layer
    __slots__ = ('o', 'net', 'l', 'g', 'kind', 'thru', 'uid')
    def __init__(s, o, net, l, g, kind, thru, uid): s.o, s.net, s.l, s.g, s.kind, s.thru, s.uid = o, net, l, g, kind, thru, uid
G = collections.defaultdict(dict); HOLES = {}
def cells(g, m=0.): x0, y0, x1, y1 = g.bounds; return [(i, j) for i in range(math.floor(x0 - m), math.floor(x1 + m) + 1) for j in range(math.floor(y0 - m), math.floor(y1 + m) + 1)]
def put(i):
    for c in cells(i.g): G[(i.l,) + c][id(i)] = i
def drop(i):
    for c in cells(i.g): G[(i.l,) + c].pop(id(i), None)
ITEMS = collections.defaultdict(list)
def add(o, kind):
    u = o.m_Uuid.AsString(); thru = kind == 'via' and o.GetViaType() != MICRO
    for l in CU:
        if o.IsOnLayer(l):
            g = shape(o, l)
            if not g.is_empty: i = It(o, o.GetNetname(), l, g, kind, thru, u); ITEMS[u].append(i); put(i)
    if kind == 'via': HOLES[u] = (xy(o.GetPosition()), o.GetDrillValue() / 2e6)
def rem(o):
    u = o.m_Uuid.AsString(); [drop(i) for i in ITEMS.pop(u, [])]; HOLES.pop(u, None)
for t in b.GetTracks(): add(t, 'via' if t.Type() == VT else 'track')
for p in b.GetPads(): add(p, 'pad')
SUP = [(l, z.GetNetname(), Polygon([xy(z.Outline().COutline(0).CPoint(k)) for k in range(z.Outline().COutline(0).PointCount())]).buffer(0)) for z in b.Zones() if not z.IsTeardropArea() for l in OUTER if z.IsOnLayer(l)]
def need(net, kind, thru, g, l, q):
    a, c = cls(net), cls(q.net)
    if 'LowCurrent' in (a, c) and a != c:
        o, on = (c, q.net) if a == 'LowCurrent' else (a, net)
        return .2 if l not in OUTER and (o == 'Power' or on == 'GND' or on.endswith('/OUT')) else .5
    if g.intersects(BGA) and q.g.intersects(BGA): return .1
    if (thru and any(g.intersects(y) for y in ADC)) or (q.thru and any(q.g.intersects(y) for y in ADC)): return .1
    if 'DAC_Bus' in (a, c) and kind == 'track' and q.kind == 'track': return .28
    return .2
BLOCK = [None]
def bad(net, kind, thru, g, l, old, off=(), hole=None):
    """first foreign copper that is too near; `old` = the copper that goes away: gaps it had already are allowed"""
    seen = set()
    for u, (h, r) in (HOLES.items() if hole is None else ()):  # foreign holes to this copper
        if abs(h[0] - g.centroid.x) < 8 and abs(h[1] - g.centroid.y) < 8 and u in ITEMS and ITEMS[u][0].net != net and any(i.l == l for i in ITEMS[u]):
            d = g.distance(Point(h)) - r
            if d < .1985 and d < min((o.distance(Point(h)) - r for o in old.get(l, ())), default=9) - .0015: return f'{ITEMS[u][0].net.split("/")[-1]} hole on {L(l)}: {d:.3f} of 0.2'
    for c in cells(g, .5):
        for k, q in G[(l,) + c].items():
            if k in seen or q.net == net or q.uid in off: continue
            seen.add(k); d = g.distance(q.g); n = need(net, kind, thru, g, l, q)
            if hole:
                e = Point(hole[0]).distance(q.g) - hole[1]
                BLOCK[0] = q
                if e < .1985 and e < min((Point(hole[2]).distance(q.g) - hole[1],)) - .0015: return f'{q.net.split("/")[-1]} {q.kind} on {L(l)} to the hole: {e:.3f} of 0.2'
            if d < n - .0015:
                was = min((h.distance(q.g) for h in old.get(l, ())), default=9)
                BLOCK[0] = q
                if d < min(was, n) - .0015 or d < .0745: return f'{q.net.split("/")[-1]} {q.kind} on {L(l)}: {d:.3f} of {n}'
    return None
D8 = [(math.cos(k * math.pi / 4), math.sin(k * math.pi / 4)) for k in range(8)]
def ang(u, v): a, c = math.hypot(*u), math.hypot(*v); return 0 if a < 1e-9 or c < 1e-9 else math.degrees(math.acos(max(-1, min(1, (u[0] * v[0] + u[1] * v[1]) / a / c))))
def octi(a, c):
    """ways from a to c in one or two straight pieces, 0/45/90 degrees"""
    dx, dy = c[0] - a[0], c[1] - a[1]; ax, ay = abs(dx), abs(dy); sx, sy = math.copysign(1, dx), math.copysign(1, dy)
    if ax < .0006 or ay < .0006 or abs(ax - ay) < .0006: return [[a, c]]
    m = min(ax, ay); return [[a, (a[0] + sx * m, a[1] + sy * m), c], [a, (c[0] - sx * m, c[1] - sy * m), c]]
ENDS = collections.defaultdict(list)
def key(q, net, l): return (net, l, round(q[0] * 50), round(q[1] * 50))
def near(q, net, l): return [t for i in (-1, 0, 1) for j in (-1, 0, 1) for t in ENDS[(net, l, round(q[0] * 50) + i, round(q[1] * 50) + j)]]
def ends(t, on):
    for q in {xy(t.GetStart()), xy(t.GetEnd())}:
        h = ENDS[key(q, t.GetNetname(), t.GetLayer())]; h.append(t) if on else h.remove(t)
for t in b.GetTracks():
    if t.Type() != VT: ends(t, True)
def uniq(ts): r = {}; [r.setdefault(t.m_Uuid.AsString(), t) for t in ts]; return list(r.values())
PADAT = [p for p in b.GetPads() if p.GetNetname()]; PG = collections.defaultdict(list)
for p in PADAT:
    for l in OUTER:
        if p.IsOnLayer(l): g = shape(p, l); [PG[(l,) + c].append((p, g)) for c in cells(g)]
def padsat(q, net, l): return [(p, g) for p, g in PG[(l, math.floor(q[0]), math.floor(q[1]))] if p.GetNetname() == net and g.distance(Point(q)) < 1e-4]
def far(t, q): s, e = xy(t.GetStart()), xy(t.GetEnd()); return e if math.dist(s, q) < math.dist(e, q) else s
def viaat(q, net, l): return any(i.kind == 'via' and i.net == net and math.dist(xy(i.o.GetPosition()), q) < .03 for i in G[(l, math.floor(q[0]), math.floor(q[1]))].values())
def chain(t, A):
    """vertices and tracks from the via outwards until something else joins"""
    net, l = t.GetNetname(), t.GetLayer(); vs, ts = [A], [t]; q = far(t, A)
    while True:
        vs.append(q); o = [u for u in uniq(near(q, net, l)) if u.m_Uuid.AsString() not in {w.m_Uuid.AsString() for w in ts}]
        if len(o) != 1 or viaat(q, net, l) or (l in OUTER and padsat(q, net, l)) or len(ts) > 5 or math.dist(A, q) > 6: return vs, ts
        ts.append(o[0]); q = far(o[0], q)
def ways(C, vs, ts):
    """[(cost, points, first kept track index, cut point)]: the new start of the chain"""
    r = []
    for k in range(1, len(vs)):
        t = ts[k - 1]; Q = vs[k]; P = vs[k - 1]; nxt = None
        if k < len(ts): u = ts[k]; nxt = (vs[k + 1][0] - Q[0], vs[k + 1][1] - Q[1]) if u.Type() != ARC else tuple(a - c for a, c in zip(xy(u.GetMid()), Q))
        base = k * .02
        for w in octi(C, Q): r.append((w, k, None, nxt, base))
        if t.Type() != ARC and math.dist(P, Q) > .05:       # meet the straight piece somewhere on its length
            u = (Q[0] - P[0], Q[1] - P[1]); n = math.hypot(*u); u = (u[0] / n, u[1] / n)
            for d in D8:
                det = d[0] * -u[1] + d[1] * u[0]
                if abs(det) < 1e-6: continue
                rx, ry = P[0] - C[0], P[1] - C[1]; s = (rx * -u[1] + ry * u[0]) / det; v = (d[0] * ry - d[1] * rx) / det
                if s > .0005 and -1e-6 < v < n - .02: X = (P[0] + u[0] * v, P[1] + u[1] * v); r.append(([C, X, Q], k, X, nxt, base))
    out = []
    for w, k, X, nxt, base in r:
        w = [w[0]] + [q for p, q in zip(w, w[1:]) if math.dist(p, q) > .0006]
        if len(w) < 2: out.append((base, [C], k)); continue
        seg = [(q[0] - p[0], q[1] - p[1]) for p, q in zip(w, w[1:])] + ([nxt] if nxt else []); bends = [ang(a, c) for a, c in zip(seg, seg[1:])]
        if any(a > 91 for a in bends): continue
        out.append((base + sum(math.dist(p, q) for p, q in zip(w, w[1:])) + sum(.1 if a < 46 and a > 1 else 0 if a <= 1 else .9 for a in bends) + sum(.35 for p, q in zip(w[1:], w[2:]) if math.dist(p, q) < .12), w, k))
    return sorted(out, key=lambda q: q[0])
log = {'moved': [], 'merged': [], 'pushed': [], 'stay': []}; nets = set(); rects = []; done = set()
def todo():
    for v in [t for t in b.GetTracks() if t.Type() == VT]:
        A = xy(v.GetPosition()); net = v.GetNetname(); r = v.GetWidth(v.TopLayer()) / 2e6; hit = {}
        for l in OUTER:
            if not v.IsOnLayer(l): continue
            for c in cells(Point(A).buffer(r)):
                for p, g in PG[(l,) + c]:
                    if p.GetNetname() == net and g.distance(Point(A)) < r - .001: hit[p.m_Uuid.AsString()] = (p, l, g)
        if TAILS is not None:
            if A[1] > YMAX or NETS and net.split('/')[-1] not in NETS: continue
            if not hit:
                near_pads = []
                for l in OUTER:
                    if not v.IsOnLayer(l): continue
                    for t in [t for t in uniq(near(A, net, l)) if min(math.dist(xy(t.GetStart()), A), math.dist(xy(t.GetEnd()), A)) < .03]:
                        vs, tt = chain(t, A); e = padsat(vs[-1], net, l)
                        if e and sum(math.dist(p, q) for p, q in zip(vs, vs[1:])) < 3: near_pads.append((math.dist(A, xy(e[0][0].GetPosition())), e[0][0], l, e[0][1]))
                near_pads = [q for q in near_pads if min(q[1].GetSizeX(), q[1].GetSizeY()) >= (380000 if v.GetViaType() != MICRO else 240000)]
                if near_pads: d, p, l, g = min(near_pads, key=lambda q: q[0]); hit[p.m_Uuid.AsString()] = (p, l, g)
            if not any(p.GetParentFootprint().GetReference() in TAILS for p, _, _ in hit.values()): continue
        if hit: yield v, A, net, r, list(hit.values())
name = lambda p: p.GetParentFootprint().GetReference() + '.' + p.GetNumber()
def attempt(v, A, net, r, hit, C):
    thru = v.GetViaType() != MICRO; layers = [l for l in CU if v.IsOnLayer(l)]; old = collections.defaultdict(list)
    [old[i.l].append(i.g) for i in ITEMS[v.m_Uuid.AsString()]]
    for l in layers:
        e = bad(net, 'via', thru, Point(C).buffer(r, 32), l, old, hole=(C, v.GetDrillValue() / 2e6, A))
        if e: return e
        if l in OUTER and any(z == l and n != net and P.intersects(Point(C).buffer(r + .2)) and not P.intersects(Point(A).buffer(r + .2)) for z, n, P in SUP): return 'would cut a supply area on ' + L(l)
    h = v.GetDrillValue() / 2e6
    for u, (q, d) in HOLES.items():
        if u != v.m_Uuid.AsString() and abs(q[0] - C[0]) < 1 and abs(q[1] - C[1]) < 1:
            g = math.dist(q, C) - h - d
            if g < .2 and g < math.dist(q, A) - h - d - .001 and math.dist(q, C) > .001: return f'hole {g:.3f} from another hole'
    plan = []; gone = []; used = collections.defaultdict(list)
    for l in layers:
        ts = [t for t in uniq(near(A, net, l)) if min(math.dist(xy(t.GetStart()), A), math.dist(xy(t.GetEnd()), A)) < .03]; mine = [(p, g) for p, m, g in hit if m == l]; cov = unary_union([g for _, g in mine]) if mine else None
        for i in list({id(i): i for c in cells(Point(A).buffer(.02)) for i in G[(l,) + c].values() if i.net == net and i.kind == 'track' and i.o.Type() != ARC}.values()):       # a track that runs through the via without an end there
            s, e = xy(i.o.GetStart()), xy(i.o.GetEnd())
            if min(math.dist(s, A), math.dist(e, A)) >= .03 and LineString([s, e]).distance(Point(A)) < .02 and LineString([s, e]).distance(Point(C)) > .003: return 'a track runs through the via on ' + L(l)
        for t in ts:
            Q = far(t, A); u = t.m_Uuid.AsString()
            if u in gone: continue
            if cov is not None and cov.buffer(.001).contains(Point(Q)) and any(math.dist(Q, xy(p.GetPosition())) < .15 for p, _ in mine) and len([w for w in uniq(near(Q, net, l)) if w.m_Uuid.AsString() != u]) == 0: gone.append(u); plan.append((l, [t], [], 0)); continue       # only joined the via to its pad
            vs, tt = chain(t, A)
            if TAILS is not None and cov is not None and cov.buffer(.001).contains(Point(vs[-1])): gone += [z.m_Uuid.AsString() for z in tt]; plan.append((l, tt, [], 0)); continue      # the tail
            if math.dist(vs[-1], C) < .03 and len(vs) == 2: gone.append(u); plan.append((l, [t], [], 0)); continue
            wd = t.GetWidth() / 1e6; ok = None; why = 'no way on ' + L(l)
            first = lambda w: (w[1][0] - w[0][0], w[1][1] - w[0][1]); W = sorted(((c + (.7 if len(w) > 1 and any(ang(first(w), z) < 2 for z in used[l]) else 0), w, k) for c, w, k in ways(C, vs, tt)), key=lambda q: q[0])      # two tracks leave the via in two directions
            for cost, w, k in W[:40]:
                if cost > sum(math.dist(p, q) for p, q in zip(vs, vs[1:k + 1])) + 2.2: continue
                o2 = collections.defaultdict(list); o2[l] = [i.g for t2 in tt[:k] for i in ITEMS[t2.m_Uuid.AsString()]] + old[l]
                e = None if len(w) < 2 else bad(net, 'track', False, LineString(w).buffer(wd / 2, 16), l, o2)
                if e is None: ok = (l, tt[:k], w, wd); break
                why = e
            if ok is None: return why
            if len(ok[2]) > 1: used[l].append(first(ok[2]))
            plan.append(ok); gone += [t2.m_Uuid.AsString() for t2 in ok[1]]
    return plan
def swap(old, new, net, l, wd):
    for t in old: rem(t); ends(t, False); rects.append((net, t.GetBoundingBox())); b.Remove(t); KEEP.append(t)
    out = []
    for p, q in new:
        t = pcbnew.PCB_TRACK(b); t.SetStart(IU(p)); t.SetEnd(IU(q)); t.SetWidth(wd); t.SetLayer(l); t.SetNet(b.FindNet(net)); b.Add(t); add(t, 'track'); ends(t, True); out.append(t); rects.append((net, t.GetBoundingBox()))
    return out
def push(q, C, r):
    """leads the foreign straight track q round the point C: one sideways shift with 45 degree bends; returns the undo or None"""
    t = q.o
    if q.kind != 'track' or t.Type() == ARC or cls(q.net) in ('LVDS', 'LowCurrent') or q.l in OUTER or t.m_Uuid.AsString() not in ITEMS: return None
    A, B = xy(t.GetStart()), xy(t.GetEnd()); n = math.dist(A, B); w = t.GetWidth(); D = r + .2005 + w / 2e6
    if n < .5: return None
    u = ((B[0] - A[0]) / n, (B[1] - A[1]) / n); m = (-u[1], u[0]); s0 = (C[0] - A[0]) * u[0] + (C[1] - A[1]) * u[1]; h0 = (C[0] - A[0]) * m[0] + (C[1] - A[1]) * m[1]; best = None
    for side in (-1, 1):
        k = h0 + side * D; a = abs(k)
        if a < .15 or a > .75: continue
        lead = a + D * .42
        for s1 in (0, .3, s0 - lead):
            for s2 in (n, n - .3, s0 + lead):
                if s1 < -1e-9 or s2 > n + 1e-9 or s1 + a > s2 - a: continue
                P = lambda s, h: (A[0] + u[0] * s + m[0] * h, A[1] + u[1] * s + m[1] * h); W = [A] + ([P(s1, 0)] if s1 > .01 else []) + [P(s1 + a, k), P(s2 - a, k)] + ([P(s2, 0)] if s2 < n - .01 else []) + [B]
                if LineString(W).distance(Point(C)) < D - .001: continue
                if any(ang((g[0] - e[0], g[1] - e[1]), (o[0] - g[0], o[1] - g[1])) > 46 for e, g, o in zip(W, W[1:], W[2:])): continue
                acute = False
                for e, g in ((W[0], W[1]), (W[-1], W[-2])):
                    for z in uniq(near(e, q.net, q.l)):
                        if z.m_Uuid.AsString() != t.m_Uuid.AsString() and z.Type() != ARC: f2 = far(z, e); acute |= ang((g[0] - e[0], g[1] - e[1]), (f2[0] - e[0], f2[1] - e[1])) < 89
                if acute or bad(q.net, 'track', False, LineString(W).buffer(w / 2e6, 16), q.l, {q.l: [q.g]}): continue
                c = len(W) + (0 if s1 == 0 else .3) + (0 if s2 == n else .3) + a
                if best is None or c < best[0]: best = (c, W)
    if best is None: return None
    A2, B2, net, l = A, B, q.net, q.l; new = swap([t], list(zip(best[1], best[1][1:])), net, l, w); return lambda: swap(new, [(A2, B2)], net, l, w)
for rnd in range(5):
    n0 = len(log['moved'])
    for v, A, net, r, hit in list(todo()):
        u = v.m_Uuid.AsString(); refs = sorted({name(p) for p, _, _ in hit})
        cs = [xy(p.GetPosition()) for p, _, _ in hit]; off = max(math.dist(A, c) for c in cs)
        if min(math.dist(A, c) for c in cs) < .021 and len(hit) == 1 or off < .021 or TAILS is not None and off < .061 and len(hit) > 1: continue
        thru = v.GetViaType() != MICRO; rec = [net.split('/')[-1], 'T' if thru else 'u', refs, [round(q, 3) for q in A], round(off, 3)]
        if cls(net) == 'LVDS' or any(q.startswith('J101.') for q in refs) or (thru and any(q.startswith('U201.') for q in refs)) or SKIP & set(refs): 
            if rnd == 0: log['stay'].append(rec + ['by rule'])
            continue
        opts = [(sum(c[0] for c in cs) / len(cs), sum(c[1] for c in cs) / len(cs))] if max(math.dist(a, c) for a in cs for c in cs) < .021 else sorted(cs, key=lambda c: sum(math.dist(c, a) for a in cs)) if len(cs) > 1 else cs
        why = None
        for C in opts:
            C = (round(C[0], 4), round(C[1], 4))
            if max(math.dist(C, c) for c in cs) > off + .02 and len(cs) > 1 and min(math.dist(A, c) for c in cs) < .021: continue
            if math.dist(C, A) < .021: continue
            BLOCK[0] = None; q = attempt(v, A, net, r, hit, C); undo = []
            while isinstance(q, str) and rnd >= 3 and len(undo) < 2 and BLOCK[0] is not None:
                z = push(BLOCK[0], C, r)
                if z is None: break
                undo.append(z); BLOCK[0] = None; q = attempt(v, A, net, r, hit, C)
            if isinstance(q, str): [z() for z in undo[::-1]]
            elif undo: log['pushed'].append(rec)
            if isinstance(q, str): why = why or q; continue
            for l, ts, w, wd in q:
                for t in ts:
                    if t.m_Uuid.AsString() in ITEMS: rem(t); ends(t, False); rects.append((net, t.GetBoundingBox())); b.Remove(t); KEEP.append(t)
                tag = ts[0]
                for p, s in zip(w, w[1:]): t = pcbnew.PCB_TRACK(b); t.SetStart(IU(p)); t.SetEnd(IU(s)); t.SetWidth(round(wd * 1e6)); t.SetLayer(l); t.SetNet(b.FindNet(net)); b.Add(t); add(t, 'track'); ends(t, True)
            rects.append((net, v.GetBoundingBox())); rem(v); twin = [w for w in b.GetTracks() if w.Type() == VT and w.m_Uuid.AsString() != u and w.GetNetname() == net and math.dist(xy(w.GetPosition()), C) < .003 and all(w.IsOnLayer(l) for l in CU if v.IsOnLayer(l))]
            if twin: b.Remove(v); KEEP.append(v); log['merged'].append(rec + [[round(q, 3) for q in C]])          # a via of this net stands there already
            else: v.SetPosition(IU(C)); add(v, 'via'); rects.append((net, v.GetBoundingBox())); log['moved'].append(rec + [[round(q, 3) for q in C]])
            why = None; break
        if why and rnd == 4: log['stay'].append(rec + [why])
    print('round', rnd, 'moved', len(log['moved']) - n0)
    if len(log['moved']) == n0 and rnd < 1: pass
gone = 0; box = collections.defaultdict(list)
for n, q in rects: q.Inflate(400000); box[n].append(q)
for z in list(b.Zones()):                                  # their teardrops are made again by drops_silk.py
    if z.IsTeardropArea() and any(q.Contains(z.GetBoundingBox().GetCenter()) for q in box.get(z.GetNetname(), ())): b.Remove(z); KEEP.append(z); gone += 1
b.Save(sys.argv[2]); json.dump(log, open(sys.argv[3], 'w'), ensure_ascii=False, indent=0)
open(sys.argv[2] + '.args', 'w').write(' '.join('--in "%s" "%s"' % (';'.join('%.2f,%.2f,%.2f,%.2f' % (q.GetLeft() / 1e6 - .5, q.GetTop() / 1e6 - .5, q.GetRight() / 1e6 + .5, q.GetBottom() / 1e6 + .5) for q in qs), n.split('/')[-1]) for n, qs in box.items()))
print('moved', len(log['moved']), 'stay', len(log['stay']), 'teardrops off', gone)
