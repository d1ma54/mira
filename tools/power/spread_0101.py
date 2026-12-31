#!/usr/bin/env python3
"""spread_0101.py IN.kicad_pcb OUT.kicad_pcb [rounds] : gives the thin tracks of the Power card more air (user, 01.01.2027): 0.3 mm to pads, vias and strange tracks where there is room.
Nothing is laid again. Every straight piece only slides sideways, its corners and T-joints ride along unchanged, so the order of the lines, the right angles and the arcs stay. Fixed: parts, wide supply tracks
with their vias, every end in a pad. Tracks that run side by side are a bundle: their distance is kept as it is. Each round is a small linear programme over all pieces at once."""
import collections, json, math, os, sys
import numpy as np, pcbnew, scipy.sparse as sp
from scipy.optimize import linprog
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon
WANT, REACH, STEP, FAR = .305, .50, .06, 1.2           # wanted gap, pairs looked at, move per round, whole move of a piece
b = pcbnew.LoadBoard(sys.argv[1]); M = 1e6; ROUNDS = int(sys.argv[3]) if len(sys.argv) > 3 else 20; VT = 'PCB_VIA'; LAY = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]
cfg = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ortho/cfg.json'))); LOUD = cfg['loud']
T = list(b.GetTracks()); xy = lambda v: (v.x / M, v.y / M); par = {}
def find(a):
    par.setdefault(a, a)
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
def tie(a, c): par[find(a)] = find(c)
FIX = 'fixed'; pt = {}                                  # point of a net -> number
def P(net, layer, p): return pt.setdefault((net, layer, round(p[0], 3), round(p[1], 3)), len(pt))
class I: pass
S, V = [], []
for t in T:
    i = I(); i.t = t; i.net = t.GetNetname()
    if t.GetClass() == VT: i.kind = 'via'; i.c = xy(t.GetPosition()); i.w = t.GetWidth(pcbnew.F_Cu) / M / 2; i.lay = LAY; V.append(i); continue
    i.kind = 'arc' if t.GetClass() == 'PCB_ARC' else 'seg'; i.a, i.c = xy(t.GetStart()), xy(t.GetEnd()); i.w = t.GetWidth() / M / 2; i.lay = [t.GetLayer()]; i.wide = i.w > .149; i.p = (P(i.net, t.GetLayer(), i.a), P(i.net, t.GetLayer(), i.c)); S.append(i)
    if i.kind == 'arc':
        o = xy(t.GetCenter()); r = math.dist(i.a, o); A = math.atan2(i.a[1] - o[1], i.a[0] - o[0]); W = t.GetAngle().AsRadians(); i.o, i.r = o, r; i.line = [(o[0] + r * math.cos(A + W * k / 12), o[1] + r * math.sin(A + W * k / 12)) for k in range(13)]; i.ax = None
    else: i.line = [i.a, i.c]; i.ax = 'h' if abs(i.a[1] - i.c[1]) < .003 else 'v' if abs(i.a[0] - i.c[0]) < .003 else None
PADS = []
for p in b.GetPads():
    L = [l for l in LAY if p.IsOnLayer(l)]
    if not L: continue
    q = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(q, L[0], 0, 1000, pcbnew.ERROR_INSIDE)
    for k in range(q.OutlineCount()): i = I(); o = q.Outline(k); i.g = Polygon([(o.CPoint(n).x / M, o.CPoint(n).y / M) for n in range(o.PointCount())]); i.net = p.GetNetname() or 'nc' + p.m_Uuid.AsString(); i.lay = L; i.kind = 'pad'; i.w = 0; i.ref = p.GetParentFootprint().GetReference(); i.c = xy(p.GetPosition()); PADS.append(i)
bynet = collections.defaultdict(list); padnet = collections.defaultdict(list)
for i in S: bynet[i.net, i.lay[0]].append(i)
for i in PADS:
    for l in i.lay: padnet[i.net, l].append(i)
X, Y = lambda n: ('x', n), lambda n: ('y', n)
def fix(n): tie(X(n), FIX); tie(Y(n), FIX)
for i in S:                                             # the piece itself
    a, c = i.p
    if i.wide: fix(a); fix(c)
    elif i.ax == 'h': tie(Y(a), Y(c))
    elif i.ax == 'v': tie(X(a), X(c))
    else: tie(X(a), X(c)); tie(Y(a), Y(c))
    if i.ax and not i.wide:
        for p in padnet[i.net, i.lay[0]]:
            if LineString(i.line).intersects(p.g): tie((Y if i.ax == 'h' else X)(a), FIX)
hosts = []; ends = collections.Counter(n for i in S for n in i.p); held = set()
KEY = {n: k for k, n in pt.items()}
for n, (net, l, x, y) in KEY.items():
    q = Point(x, y)
    if any(p.g.distance(q) < .001 for p in padnet[net, l]): fix(n); held.add(n); continue
    for i in bynet[net, l]:
        if n in i.p: continue
        d = LineString(i.line).distance(q)
        if d < .004:
            held.add(n)
            if i.ax == 'h': tie(Y(n), Y(i.p[0])); hosts.append((n, i, 0))
            elif i.ax == 'v': tie(X(n), X(i.p[0])); hosts.append((n, i, 1))
            else: tie(X(n), X(i.p[0])); tie(Y(n), Y(i.p[0]))
            if i.wide: fix(n)
        elif d < i.w and i.wide: fix(n); held.add(n)
for k, v in enumerate(V):
    v.n = -1 - k; at = [n for n, (net, l, x, y) in KEY.items() if net == v.net and math.dist((x, y), v.c) < v.w - .02]
    for n in at: tie(X(n), X(v.n)); tie(Y(n), Y(v.n)); held.add(n)
    if not at or any(LineString(i.line).distance(Point(v.c)) < i.w + .01 for l in LAY for i in bynet[v.net, l] if i.wide) or any(p.g.distance(Point(v.c)) < .05 for l in LAY for p in padnet[v.net, l]): fix(v.n)
POUR = []                                               # supply areas on the outer layers: what crosses one stays where it is, the rest does not come nearer
for z in b.Zones():
    if z.GetIsRuleArea() or z.GetNetname() in ('GND', '+3V3_AON'): continue
    for l in (pcbnew.F_Cu, pcbnew.B_Cu):
        if z.IsOnLayer(l): o = z.Outline().Outline(0); i = I(); i.kind = 'pad'; i.pour = True; i.net = z.GetNetname(); i.lay = [l]; i.w = 0; i.ref = 'pour'; i.c = (0, 0); i.g = Polygon([xy(o.CPoint(k)) for k in range(o.PointCount())]).buffer(0); POUR.append(i)
for z in POUR:
    for i in S:
        if i.lay == z.lay and i.net != z.net and not i.wide and LineString(i.line).distance(z.g) < i.w: fix(i.p[0]); fix(i.p[1])
    for v in V:
        if v.net != z.net and z.g.distance(Point(v.c)) < v.w: fix(v.n)
for n in KEY:
    if ends[n] == 1 and n not in held: fix(n)
idx = {}; root = find(FIX)
def var(a):
    r = find(a); return -1 if r == root else idx.setdefault(r, len(idx))
for i in S: i.v = [(var(X(n)), var(Y(n))) for n in i.p]
for v in V: v.v = [(var(X(v.n)), var(Y(v.n)))]
N = len(idx); pos = np.zeros(N); print('pieces', len(S), 'vias', len(V), 'may move', N, flush=True)
D = lambda k, z: 0. if k < 0 else z[k]
def geom(i, z):
    if i.kind == 'pad': return i.g
    if i.kind == 'via': return Point(i.c[0] + D(i.v[0][0], z), i.c[1] + D(i.v[0][1], z))
    if i.kind == 'arc': dx, dy = D(i.v[0][0], z), D(i.v[0][1], z); return LineString([(x + dx, y + dy) for x, y in i.line])
    return LineString([(i.a[0] + D(i.v[0][0], z), i.a[1] + D(i.v[0][1], z)), (i.c[0] + D(i.v[1][0], z), i.c[1] + D(i.v[1][1], z))])
ALL = [i for i in S] + V + PADS + POUR; e = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(e, True)
ring = [xy(e.Outline(0).CPoint(k)) for k in range(e.Outline(0).PointCount())]; i = I(); i.kind = 'pad'; i.g = LineString(ring + ring[:1]); i.net = 'EDGE'; i.lay = LAY; i.w = 0; i.ref = ''; i.c = (0, 0); ALL.append(i)
def loud(n): k = n.split('/')[-1]; return any(z in k for z in LOUD)
def side(i, k, j, m, G):                                # do both run side by side: a bundle
    if i.kind == 'arc' and j.kind == 'arc': return True
    if i.kind == 'seg' and j.kind == 'seg' and i.ax == j.ax and i.ax:
        q = 0 if i.ax == 'h' else 1; a, c = G[k].bounds, G[m].bounds; return min(a[q + 2], c[q + 2]) - max(a[q], c[q]) > .5
    return False
def pairs(z):
    G = [geom(i, z) for i in ALL]; t = STRtree([g.buffer(i.w) if i.w else g for g, i in zip(G, ALL)]); A, C = t.query([g.buffer(i.w + REACH) for g, i in zip(G, ALL)], predicate='intersects'); out = []
    for k, m in zip(A, C):
        if k >= m: continue
        i, j = ALL[k], ALL[m]
        if (i.kind == 'pad' and j.kind == 'pad') or not set(i.lay) & set(j.lay): continue
        own = i.net == j.net
        if own and not ('via' in (i.kind, j.kind) and (i.kind in ('via', 'pad') and j.kind in ('via', 'pad'))): 
            if i.kind == 'pad' or j.kind == 'pad' or 'via' in (i.kind, j.kind) or set(i.p) & set(j.p): continue
        g = G[k].distance(G[m]) - i.w - j.w
        if g <= 0 and (hasattr(i, 'pour') or hasattr(j, 'pour')): continue
        if own and (g < .02 or (start and (k, m) not in start and i.kind != 'pad' and j.kind != 'pad')): continue
        if g < REACH: out.append((k, m, g, own, G))
    return out
def low(i, j, g0, own):                                 # what a pair must keep
    if own: return min(g0, .12 if 'pad' in (i.kind, j.kind) else .2)
    return min(g0, .6 if loud(i.net) != loud(j.net) else .3)
start = {}
def near(i, g, q):                                      # weights of the variables at the point q of a piece
    if i.kind == 'pad': return []
    if i.kind in ('via', 'arc'): return [(i.v[0], 1.)]
    a, c = g.coords[0], g.coords[1]; L = math.dist(a, c); t = min(1, max(0, ((q[0] - a[0]) * (c[0] - a[0]) + (q[1] - a[1]) * (c[1] - a[1])) / L / L)) if L > 1e-6 else 0; return [(i.v[0], 1 - t), (i.v[1], t)]
from shapely.ops import nearest_points
def count(R):
    h = collections.Counter()
    for k, m, g, own, G in R:
        i, j = ALL[k], ALL[m]
        if not own and g < .297 and not hasattr(i, 'pour') and not hasattr(j, 'pour'): h['bundle' if side(i, k, j, m, G) else 'other'] += 1; h['<0.25'] += g < .247 and not side(i, k, j, m, G)
    return dict(h)
def orders(z):                                          # a straight piece keeps its direction, an end on another piece stays on it
    out = []
    for i in S:
        if not i.ax or i.wide: continue
        q = 0 if i.ax == 'h' else 1; s = 1 if i.c[q] > i.a[q] else -1; L0 = abs(i.c[q] - i.a[q]); keep = min(L0, .1)
        for n, o in ((0, i.a), (1, i.c)):
            for p in padnet[i.net, i.lay[0]]:
                if p.g.distance(Point(o)) < .001: x = p.g.bounds; d = (x[q + 2] - o[q]) if (s > 0) == (n == 0) else (o[q] - x[q]); keep = max(keep, min(L0, d + .1))
        out.append((i.v[1][q], i.v[0][q], s, L0 - keep))
    for n, i, q in hosts:
        if i.wide: continue
        o = KEY[n][2 + q]; k = var((X if q == 0 else Y)(n)); lo, hi = (0, 1) if i.a[q] < i.c[q] else (1, 0); e_ = (i.a, i.c); out.append((k, i.v[lo][q], 1, max(0, o - e_[lo][q]))); out.append((i.v[hi][q], k, 1, max(0, e_[hi][q] - o)))
    return out
ORD = orders(pos); R = pairs(pos); print('start', count(R), flush=True); best = pos.copy()
for k, m, g, own, G in R: start[k, m] = g
for r in range(ROUNDS):
    rows, rhs, soft, coh, KM = [], [], [], [], []; STEP = .06 * .85 ** max(0, r - 6)
    for k, m, g, own, G in R:
        i, j = ALL[k], ALL[m]; p, q = nearest_points(G[k], G[m]); d = math.dist(p.coords[0], q.coords[0])
        if d < 1e-6: continue
        u = ((q.x - p.x) / d, (q.y - p.y) / d); w = collections.Counter()
        for s, L in ((-1, near(i, G[k], (p.x, p.y))), (1, near(j, G[m], (q.x, q.y)))):
            for (vx, vy), f in L:
                if vx >= 0: w[vx] += s * f * u[0]
                if vy >= 0: w[vy] += s * f * u[1]
        w = {a: c for a, c in w.items() if abs(c) > 1e-9}
        if not w: continue
        lo = low(i, j, start.get((k, m), 9), own); rows.append(w); KM.append((k, m, (round(p.x, 2), round(p.y, 2), round(g, 3), round(lo, 3)))); rhs.append(g - lo); bun = side(i, k, j, m, G)
        if not own and not bun and g < WANT + .1 and not hasattr(i, 'pour') and not hasattr(j, 'pour'): soft.append((w, WANT - g, 1.))
        if bun and g < .42 and not own: coh.append((w, start.get((k, m), g) - g))
    n, ns, nc = N, len(soft), len(coh); nr = len(rows) + len(ORD); tot = 2 * n + ns + nc + nr      # up, down, slack of the wish, change of a bundle, trouble of every single rule
    c = np.concatenate([np.full(2 * n, .004), np.array([s[2] for s in soft]), np.full(nc, .6), np.full(nr, 60.)]); a, y, val, bb = [], [], [], []; k = 0
    def add(w, free, extra=(), h=True):                 # sum(w*d) >= -free
        global k
        for q, f in w.items(): a.extend((k, k)); y.extend((q, n + q)); val.extend((-f, f))
        for q, f in extra: a.append(k); y.append(q); val.append(-f)
        if h is not None: a.append(k); y.append(2 * n + ns + nc + h); val.append(-1)
        bb.append(free); k += 1
    for h, (w, f) in enumerate(zip(rows, rhs)): add(w, f, (), h)
    for q, (w, f, _) in enumerate(soft): add(w, -f, ((2 * n + q, 1),), None)
    for q, (w, f) in enumerate(coh): add(w, -f, ((2 * n + ns + q, 1),), None); add({x: -v for x, v in w.items()}, f, ((2 * n + ns + q, 1),), None)
    for h, (hi, lo, s, f) in enumerate(ORD):
        if hi == lo: continue
        w = collections.Counter(); 
        if hi >= 0: w[hi] += s
        if lo >= 0: w[lo] -= s
        add(w, f + s * (D(hi, pos) - D(lo, pos)), (), len(rows) + h)
    up = np.minimum(STEP, np.maximum(0, FAR - pos)); dn = np.minimum(STEP, np.maximum(0, FAR + pos)); bd = [(0, u) for u in up] + [(0, u) for u in dn] + [(0, None)] * (ns + nc + nr)
    q = linprog(c, A_ub=sp.csr_matrix((val, (a, y)), shape=(k, tot)), b_ub=np.array(bb), bounds=bd, method='highs-ipm')
    if q.x is None: print('no solution', q.message); break
    d = q.x[:n] - q.x[n:2 * n]; pos = pos + d; R = pairs(pos); print('round', r + 1, count(R), 'moved %.3f' % np.abs(d).max(), 'pieces', int((np.abs(d) > .002).sum()), 'trouble', [(float(round(v, 3)), ALL[KM[h][0]].net.split('/')[-1], ALL[KM[h][1]].net.split('/')[-1], KM[h][2]) if h < len(rows) else (float(round(v, 3)), 'order') for h, v in enumerate(q.x[2 * n + ns + nc:]) if v > .002][:6], flush=True)
    if np.abs(d).max() < .004: break
pos = np.round(pos / .005) * .005; mv = lambda p, v: pcbnew.VECTOR2I(round((p[0] + D(v[0], pos)) * M), round((p[1] + D(v[1], pos)) * M)); R = pairs(pos)
json.dump([(ALL[k].kind, ALL[m].kind, ALL[k].net, ALL[m].net, getattr(ALL[k], 'ref', ''), getattr(ALL[m], 'ref', ''), round(g, 3), round(nearest_points(G[k], G[m])[0].x, 2), round(nearest_points(G[k], G[m])[0].y, 2), ALL[k].lay[0] if len(ALL[k].lay) == 1 else ALL[m].lay[0], [a for i in (ALL[k], ALL[m]) if i.kind != 'pad' for q in i.v for a in q]) for k, m, g, own, G in R if not own and g < .297 and 'pour' not in (getattr(ALL[k], 'ref', ''), getattr(ALL[m], 'ref', '')) and not side(ALL[k], k, ALL[m], m, G)], open(os.environ.get('LEFT', os.devnull), 'w'))
print('end', count(R), 'moved more than 0.02:', int((np.abs(pos) > .02).sum()), 'most %.2f' % np.abs(pos).max())
for i in V: i.t.SetPosition(mv(i.c, i.v[0]))
for i in S:
    if i.wide: continue
    if i.kind == 'arc': i.t.Move(pcbnew.VECTOR2I(round(D(i.v[0][0], pos) * M), round(D(i.v[0][1], pos) * M)))
    else: i.t.SetStart(mv(i.a, i.v[0])); i.t.SetEnd(mv(i.c, i.v[1]))
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(sys.argv[2], b)
