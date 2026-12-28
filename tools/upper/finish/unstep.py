#!/usr/bin/env python3
"""unstep.py IN OUT [LOG.json] : takes out the small sideways steps of the routing grid (28.12.2026, asked by the project manager).

A step is a piece shorter than 0.23 mm that joins two parallel tracks of one net standing 0.003..0.16 mm apart. The nodes around it
(ends of tracks, vias) get small displacements that
  keep the direction of every straight track, move arcs as a whole, leave the pads where they are, keep T joins on their track,
  and put the two parallel tracks on one line; of all solutions the one that moves the fewest nodes is taken (reweighted least squares).
A change is kept only if no gap to another net gets below its rule, or, where it is below already, below what it was. The teardrops
of the moved copper are taken off (rectangles and nets for drops_silk.py --in are printed); run the DRC afterwards. Needs numpy."""
import sys, math, json, collections, pcbnew, numpy as np
b = pcbnew.LoadBoard(sys.argv[1]); CU = list(b.GetEnabledLayers().CuStack()); LIM = .16; PUSH, NEAR, DEEP = 150000, .04, 3; KEEP = []; VIA, ARC = pcbnew.PCB_VIA_T, pcbnew.PCB_ARC_T
U201 = b.FindFootprintByReference('U201').GetCourtyard(pcbnew.F_CrtYd).BBox()
P = lambda v: (v.x, v.y); COPY = lambda v: pcbnew.VECTOR2I(v.x, v.y)          # GetStart() gives a reference into the track
cls = lambda n: b.FindNet(n).GetNetClassName()
PADS = collections.defaultdict(list)
for f in b.GetFootprints():
    for p in f.Pads(): PADS[p.GetNetCode()].append(p)
CLS = {}
def klass(o):
    n = o.GetNetname()
    if n not in CLS: CLS[n] = str(cls(n)) if n else ''
    return CLS[n]
# ---- grid of copper for the gap checks
G = collections.defaultdict(set); CELL = 1000000; ITEM = {}
def cells(o, m=0):
    q = o.GetBoundingBox()
    return [(x, y) for x in range((q.GetLeft() - m) // CELL, (q.GetRight() + m) // CELL + 1) for y in range((q.GetTop() - m) // CELL, (q.GetBottom() + m) // CELL + 1)]
def uid(o): return o.m_Uuid.AsString()
def put(o): ITEM[uid(o)] = o; [G[c].add(uid(o)) for c in cells(o)]
def take(o): [G[c].discard(uid(o)) for c in cells(o)]; ITEM.pop(uid(o), None)
for t in b.GetTracks(): put(t)
for ps in PADS.values():
    for p in ps: put(p)
def rule(o, q, l):
    a, c = klass(o), klass(q)
    if 'LowCurrent' in (a, c) and a != c:
        other = q if a == 'LowCurrent' else o
        return 200000 if l not in (pcbnew.F_Cu, pcbnew.B_Cu) and (klass(other) == 'Power' or other.GetNetname() == 'GND' or other.GetNetname().endswith('/OUT')) else 500000
    if o.GetBoundingBox().Intersects(U201) and q.GetBoundingBox().Intersects(U201): return 100000
    if 'DAC_Bus' in (a, c) and o.Type() != VIA and q.Type() in (pcbnew.PCB_TRACE_T, ARC): return 280000
    return 200000
def gaps(o):
    """{(foreign item, layer): gap} only where the gap is below the rule"""
    r = {}
    for k in {u for c in cells(o, 500000) for u in G[c]}:
        q = ITEM[k]
        if q.GetNetCode() == o.GetNetCode():
            if o.Type() == VIA and q.Type() == VIA and k != uid(o) and P(o.GetPosition()) != P(q.GetPosition()):
                h = math.dist(P(o.GetPosition()), P(q.GetPosition())) - (o.GetDrillValue() + q.GetDrillValue()) / 2
                if h < 250000: r[(k, -1)] = h
            continue
        for l in CU:
            if not (o.IsOnLayer(l) and q.IsOnLayer(l)): continue
            need = rule(o, q, l); a, c = o.GetEffectiveShape(l), q.GetEffectiveShape(l)
            if a.Collide(c, need - 500):
                lo, hi = 0, need
                while hi - lo > 1000:
                    m = (lo + hi) // 2
                    if a.Collide(c, m): hi = m
                    else: lo = m
                r[(k, l)] = lo
            if VIA in (o.Type(), q.Type()):                   # hole to copper
                v, w = (o, q) if o.Type() == VIA else (q, o); hs = pcbnew.SHAPE_CIRCLE(v.GetPosition(), v.GetDrillValue() // 2); ws = w.GetEffectiveShape(l)
                if ws.Collide(hs, 249000):
                    lo, hi = 0, 250000
                    while hi - lo > 1000:
                        m = (lo + hi) // 2
                        if ws.Collide(hs, m): hi = m
                        else: lo = m
                    r[(k, l, 'hole')] = lo
    return r

class Net:
    """nodes = track ends (layer, x, y) and vias; edges and constraints of one net around a place"""
    def __init__(s, nc, box, moved=()):
        s.T = [t for t in {u: ITEM[u] for c in box for u in G[c] if ITEM[u].GetNetCode() == nc and ITEM[u].Type() in (pcbnew.PCB_TRACE_T, ARC)}.values()]
        s.V = [t for t in {u: ITEM[u] for c in box for u in G[c] if ITEM[u].GetNetCode() == nc and ITEM[u].Type() == VIA}.values()]
        s.P = PADS[nc]; s.n = {}; s.tr = {}
        inside = set(box)
        nd = lambda k: s.n.setdefault(k, len(s.n))
        for t in s.T: s.tr[uid(t)] = (nd((t.GetLayer(), *P(t.GetStart()))), nd((t.GetLayer(), *P(t.GetEnd()))))
        s.vn = {uid(v): nd(('v', *P(v.GetPosition()))) for v in s.V}                      # vias on one spot share a node
        s.fix = {i for k, i in s.n.items() if (k[1] // CELL, k[2] // CELL) not in inside}
        s.eq = []; s.perp = []; s.pin = collections.defaultdict(set)                                                          # equal displacement; (node, node, normal)
        deg = collections.Counter(i for q in s.tr.values() for i in q); adj = collections.defaultdict(set)
        for a, c in s.tr.values(): adj[a].add(c); adj[c].add(a)
        arcs_only = {i for t in s.T if t.Type() == ARC for i in s.tr[uid(t)]} - {i for t in s.T if t.Type() != ARC for i in s.tr[uid(t)]}   # a rounding laid over a join
        for v in s.V:
            i = s.vn[uid(v)]; x, y = P(v.GetPosition())
            for l in CU:
                if not v.IsOnLayer(l): continue
                near = [(math.dist((x, y), k[1:]), j) for k, j in s.n.items() if k[0] == l and math.dist((x, y), k[1:]) < v.GetWidth(l) / 2]
                ex = {j for d, j in near if d < 3000}; s.eq += [(i, j) for j in ex]
                for d, j in near:
                    if j not in ex and not (adj[j] & ex) and not any(j2 in ex for j3 in adj[j] for j2 in adj[j3]): s.eq.append((i, j))
        for p in s.P:
            if not any(c in inside for c in cells(p)): continue
            c = P(p.GetPosition()); on = [(math.dist(c, k[1:]), i) for k, i in s.n.items() if (k[0] == 'v' or p.IsOnLayer(k[0])) and p.HitTest(pcbnew.VECTOR2I(int(k[1]), int(k[2])))]
            on = [(d, i) for d, i in on]; ctr = {i for d, i in on if d < 3000}; s.pin[uid(p)] |= {i for d, i in on if d < 8000}
            for d, i in on:
                if uid(p) in moved or i in arcs_only: continue
                if i in ctr or not (adj[i] & ctr or any(j2 in ctr for j in adj[i] for j2 in adj[j])): s.fix.add(i)
            if not on:
                for t in s.T:
                    if p.IsOnLayer(t.GetLayer()) and t.HitTest(p.GetPosition(), 0): s.fix |= set(s.tr[uid(t)])
        for t in s.T:                                                                     # joins in the middle of a track
            if t.Type() == ARC: continue
            a, c = s.tr[uid(t)]; A, C = P(t.GetStart()), P(t.GetEnd()); L = math.dist(A, C)
            if L < 1000: continue
            u = ((C[0] - A[0]) / L, (C[1] - A[1]) / L); w = t.GetWidth() / 2
            for k, i in s.n.items():
                if i in (a, c) or (k[0] != t.GetLayer() and k[0] != 'v'): continue
                if k[0] == 'v' and not any(uid(v) in s.vn and s.vn[uid(v)] == i and v.IsOnLayer(t.GetLayer()) for v in s.V): continue
                d = (k[1] - A[0], k[2] - A[1]); z = d[0] * u[0] + d[1] * u[1]
                if 0 < z < L and abs(d[0] * u[1] - d[1] * u[0]) < w: s.perp.append((i, a, (-u[1], u[0]), uid(t)))

def steps():
    at = collections.defaultdict(list); hole = collections.defaultdict(list); out = []
    for t in b.GetTracks():
        if t.Type() == VIA: hole[(t.GetNetCode(), *P(t.GetPosition()))].append(t)
        else:
            for e, o in ((t.GetStart(), t.GetEnd()), (t.GetEnd(), t.GetStart())): at[(t.GetNetCode(), *P(e))].append((t, o))
    for t in b.GetTracks():
        if t.Type() != pcbnew.PCB_TRACE_T or not 3000 < t.GetLength() < 230000: continue
        s, e, nc = P(t.GetStart()), P(t.GetEnd()), t.GetNetCode()
        def nb(p):
            for q, o in at[(nc, *p)]:
                if uid(q) == uid(t) or q.Type() == ARC or q.GetLength() < 150000: continue
                if q.GetLayer() == t.GetLayer() or any(v.IsOnLayer(q.GetLayer()) and v.IsOnLayer(t.GetLayer()) for v in hole[(nc, *p)]): yield q, P(o)
        for q, o in nb(s):
            for r, z in nb(e):
                u, v = (s[0] - o[0], s[1] - o[1]), (z[0] - e[0], z[1] - e[1]); n = math.hypot(*u) * math.hypot(*v)
                if (u[0] * v[0] + u[1] * v[1]) / n < .9995: continue
                side = (u[0] * (e[1] - s[1]) - u[1] * (e[0] - s[0])) / math.hypot(*u)
                if 3000 < abs(side) < LIM * 1e6: out.append((abs(side), uid(t), uid(q), uid(r)))
    return sorted(set(out))

def solve(net, t, q, r, hold, part=None, force=None, press=()):
    """displacements of all nodes, or None; part = share of the step taken by the first of the two tracks"""
    N = len(net.n); rows = []; rhs = []; key = {i: k for k, i in net.n.items()}
    def add(co, v=0.):
        x = np.zeros(2 * N)
        for i, c in co: x[2 * i] += c[0]; x[2 * i + 1] += c[1]
        rows.append(x); rhs.append(v)
    for i, j in net.eq: add([(i, (1, 0)), (j, (-1, 0))]); add([(i, (0, 1)), (j, (0, -1))])
    for tr in net.T:
        k = uid(tr); a, c = net.tr[k]
        if k == t or a == c: continue
        A, C = key[a][1:], key[c][1:]; L = math.dist(A, C)
        if tr.Type() == ARC or L < 1000: add([(a, (1, 0)), (c, (-1, 0))]); add([(a, (0, 1)), (c, (0, -1))]); continue
        n = (-(C[1] - A[1]) / L, (C[0] - A[0]) / L); add([(a, n), (c, (-n[0], -n[1]))])
    for i, a, n, k in net.perp:
        if k != t: add([(i, n), (a, (-n[0], -n[1]))])
    force = force or {}; fixed = (set(net.fix) | ({hold} if hold is not None else set())) - set(force)
    for i, n, v in press: add([(i, n)], v)
    for i, v in force.items(): add([(i, (1, 0))], v[0]); add([(i, (0, 1))], v[1])
    if q is not None:
        a, c = net.tr[t]; A, C = key[net.tr[q][0]][1:], key[net.tr[q][1]][1:]; L = math.dist(A, C); n = (-(C[1] - A[1]) / L, (C[0] - A[0]) / L)
        pa, pc = key[a][1:], key[c][1:]; add([(c, n), (a, (-n[0], -n[1]))], -((pc[0] - pa[0]) * n[0] + (pc[1] - pa[1]) * n[1]))
        if part is not None: add([(a, n)], part * ((pc[0] - pa[0]) * n[0] + (pc[1] - pa[1]) * n[1]))
    M = np.array(rows); y = np.array(rhs); free = np.array([j for j in range(2 * N) if j // 2 not in fixed]); M = M[:, free]; w = np.ones(len(free)); x = None
    for _ in range(12):
        Mw = M * w; z, *_r = np.linalg.lstsq(Mw @ Mw.T, y, rcond=1e-11); x = w * (Mw.T @ z); m = np.abs(x) / 1e5
        if np.abs(M @ x - y).max() > 300: return None
        w = np.sqrt(np.hypot(m, .003)) ** 1.5 if _ < 11 else w
    d = np.zeros(2 * N); d[free] = np.where(np.abs(x) < 40, 0, x); d = d.reshape(N, 2)
    return d if np.hypot(d[:, 0], d[:, 1]).max() < LIM * 1.6e6 else None

def push(o, k, want, depth):
    """the foreign track or via k steps aside from o until the gap is `want`; list of old places or None"""
    q = ITEM.get(k)
    if q is None or q.Type() not in (VIA, pcbnew.PCB_TRACE_T) or klass(q) == 'LVDS': return None                # fast pairs stay as they are
    lay = [l for l in CU if o.IsOnLayer(l) and q.IsOnLayer(l)]; g = min((v for (u, *_), v in gaps(o).items() if u == k), default=want); need = want - g + 3000
    if need > PUSH: return None
    if need <= 3000: return []
    c0 = P(q.GetPosition()) if q.Type() == VIA else None
    if q.Type() == VIA:
        if o.Type() == VIA: z = P(o.GetPosition())
        else:
            A, C = P(o.GetStart()), P(o.GetEnd()); L = math.dist(A, C) or 1; m = max(0, min(1, ((c0[0] - A[0]) * (C[0] - A[0]) + (c0[1] - A[1]) * (C[1] - A[1])) / L / L)); z = (A[0] + (C[0] - A[0]) * m, A[1] + (C[1] - A[1]) * m)
        h = math.dist(z, c0)
        if h < 1000: return None
        n = ((c0[0] - z[0]) / h, (c0[1] - z[1]) / h)
    else:
        A, C = P(q.GetStart()), P(q.GetEnd()); L = math.dist(A, C)
        if L < 1000: return None
        n = (-(C[1] - A[1]) / L, (C[0] - A[0]) / L); w = o.GetBoundingBox().GetCenter() if o.Type() != VIA else o.GetPosition()
        E = [P(w)] if o.Type() == VIA else [P(o.GetStart()), P(o.GetEnd())]; z = min(E, key=lambda e: seg_d(e, A, C))
        if (A[0] - z[0]) * n[0] + (A[1] - z[1]) * n[1] < 0: n = (-n[0], -n[1])
    net = Net(q.GetNetCode(), {(x + i, y + j) for x, y in cells(q, 600000) for i in (-1, 0, 1) for j in (-1, 0, 1)})
    nodes = [net.vn[uid(q)]] if q.Type() == VIA else list(net.tr[uid(q)])
    d = solve(net, None, None, None, None, None, None, [(i, n, need) for i in nodes])
    if d is None: return None
    x = apply(net, d, None, depth - 1)
    return x[1] if isinstance(x, list) else None

def apply(net, d, t=None, depth=DEEP):
    """moves the copper by d; [moves, old places] or (gap, reason) with everything put back"""
    key = {i: k for k, i in net.n.items()}; mv = []
    for o in net.T:
        a, c = net.tr[uid(o)]
        if not (d[a].any() or d[c].any()): continue
        A, C = key[a][1:], key[c][1:]; A2, C2 = (A[0] + d[a][0], A[1] + d[a][1]), (C[0] + d[c][0], C[1] + d[c][1])
        if uid(o) != t and o.Type() != ARC and math.dist(A, C) > 1000 and (C2[0] - A2[0]) * (C[0] - A[0]) + (C2[1] - A2[1]) * (C[1] - A[1]) < 0: return (-1, 'no length left in the next track')
        mv.append((o, A2, C2, d[a]))
    mv += [(v, (key[net.vn[uid(v)]][1] + d[net.vn[uid(v)]][0], key[net.vn[uid(v)]][2] + d[net.vn[uid(v)]][1]), None, None) for v in net.V if d[net.vn[uid(v)]].any()]
    if not mv: return None
    old = {uid(o): gaps(o) for o, *_ in mv}; save = []
    for o, A2, C2, da in mv:
        take(o)
        if o.Type() == VIA: save.append((o, COPY(o.GetPosition()))); o.SetPosition(pcbnew.VECTOR2I(round(A2[0]), round(A2[1])))
        elif o.Type() == ARC:
            save.append((o, COPY(o.GetStart()), COPY(o.GetMid()), COPY(o.GetEnd()))); m = COPY(o.GetMid()); w = pcbnew.VECTOR2I(round(da[0]), round(da[1])); s, e = COPY(o.GetStart()), COPY(o.GetEnd()); o.SetStart(s + w); o.SetMid(m + w); o.SetEnd(e + w)
        else: save.append((o, COPY(o.GetStart()), COPY(o.GetEnd()))); o.SetStart(pcbnew.VECTOR2I(round(A2[0]), round(A2[1]))); o.SetEnd(pcbnew.VECTOR2I(round(C2[0]), round(C2[1])))
    for o, *_ in mv: put(o)
    bad = []
    for o, *_ in mv:
        for k, g in gaps(o).items():
            was = old[uid(o)].get(k, 9e9)
            if g < was - 2000: bad.append((round(g / 1e6, 3), ITEM[k[0]].GetNetname().split('/')[-1]))
    if not bad: return [mv, save]
    if depth and min(bad)[0] > NEAR:
        done_ = list(save)
        for _ in range(6):
            now = [(o, k, g, min(rule(o, ITEM[k[0]], k[1]), old[uid(o)].get(k, 9e9))) for o, *_z in mv for k, g in gaps(o).items() if len(k) == 2 and k[1] >= 0 and g < old[uid(o)].get(k, 9e9) - 2000]
            if not now:
                if all(g >= old[uid(o)].get(k, 9e9) - 2000 for o, *_z in mv for k, g in gaps(o).items()): return [mv, done_]
                break
            o, k, g, want = min(now, key=lambda z: z[2] - z[3]); x = push(o, k[0], want, depth)
            if x is None: break
            done_ = x + done_
        restore(done_); g = min(bad); return (g[0], 'gap %.3f mm to %s' % g)
    restore(save); g = min(bad); return (g[0], 'gap %.3f mm to %s' % g)

def restore(save):
    for o, *z in save:
        take(o)
        if o.Type() == VIA: o.SetPosition(z[0])
        elif o.Type() == ARC: o.SetStart(z[0]); o.SetMid(z[1]); o.SetEnd(z[2])
        else: o.SetStart(z[0]); o.SetEnd(z[1])
        put(o)

def attempt(side, t, q, r):
    T = ITEM[t]; box = {(x, y) for x0, y0 in cells(T) for x in range(x0 - 1, x0 + 2) for y in range(y0 - 1, y0 + 2)}
    for k in (q, r): box |= set(cells(ITEM[k], 600000))
    net = Net(T.GetNetCode(), box); why = 'the pads on both sides are not on one line'; best = None
    for hold, part in [(h, None) for h in (None, *net.tr[q], *net.tr[r])] + [(None, f) for f in (0, 1, .5, .25, .75, .35, .65, .1, .9, -.3, 1.3, -.7, 1.7)]:
        d = solve(net, t, q, r, hold, part)
        if d is None: continue
        res = apply(net, d, t)
        if isinstance(res, list): return (*res, net)
        if res and (best is None or res[0] > best[0]): best = res; why = res[1]
    return why

def merge(t, q, r):
    """the step and its neighbours on one layer become one track"""
    for k in (q, r):
        if t not in ITEM or k not in ITEM: continue
        a, c = ITEM[t], ITEM[k]
        if a.GetLayer() != c.GetLayer() or a.GetWidth() != c.GetWidth(): continue
        E = [P(a.GetStart()), P(a.GetEnd())]; K = [P(c.GetStart()), P(c.GetEnd())]; m = min(((math.dist(x, y), x, y) for x in E for y in K))
        if m[0] > 5: continue
        far = max(((math.dist(x, y), x, y) for x in E + K for y in E + K)); take(a); take(c); c.SetStart(pcbnew.VECTOR2I(*far[1])); c.SetEnd(pcbnew.VECTOR2I(*far[2])); b.Remove(a); KEEP.append(a); put(c); t = k

done = []; left = {}; area = []
# ---- resistors of the channels: 0.0125 / 0.025 mm off the pin they are wired to
def nudge(group):
    """group = [(reference, dx, dy)] in nm: parts and everything tied to their pads move together, or nothing does"""
    F = [(b.FindFootprintByReference(r), x, y) for r, x, y in group]; saves = []; nets = collections.defaultdict(dict); L = []
    for f, x, y in F:
        for p in f.Pads(): nets[p.GetNetCode()][uid(p)] = (x, y); L.append(p)
    def parts(k):
        for p in L: take(p)
        for f, x, y in F: f.Move(pcbnew.VECTOR2I(int(k * x), int(k * y)))
        for p in L: put(p)
    old = {uid(p): gaps(p) for p in L if p.GetNetCode() > 0}; made = []
    todo = []
    for nc, ps in nets.items():
        if nc <= 0: continue
        box = {(x, y) for p in L if p.GetNetCode() == nc for x0, y0 in cells(p) for x in range(x0 - 3, x0 + 4) for y in range(y0 - 3, y0 + 4)}
        net = Net(nc, box, ps); force = {i: v for k, v in ps.items() for i in net.pin[k]}
        if force: todo.append((net, solve(net, None, None, None, None, None, force)))
    if any(d is None for _, d in todo): return 'no solution'
    parts(1)
    for net, d in todo:
        x = apply(net, d)
        if x is None: continue
        if isinstance(x, tuple): [restore(q) for q in reversed(saves)]; parts(-1); return x[1]
        saves.append(x[1]); made += [(o.GetNetname(), z) for o, *z in x[1]]
    for p in L:
        if p.GetNetCode() > 0:
            for k, g in gaps(p).items():
                if g < min(old[uid(p)].get(k, 9e9) - 2000, 198500 if max(abs(v) for q in group for v in q[1:]) < 13000 else 9e9): [restore(q) for q in reversed(saves)]; parts(-1); return 'part gap %.3f' % (g / 1e6)
    for f, *_ in F:
        for p in f.Pads(): area.append((p.GetNetname(), p.GetPosition().x / 1e6, p.GetPosition().y / 1e6))
    for n, z in made: area.extend((n, q.x / 1e6, q.y / 1e6) for q in z)
    return None

# ---- rounding arcs that only fill the corner between a step and its neighbours go; the branch gets its second rounding by mirror
def bare(t):
    T = ITEM[t]; nc, l = T.GetNetCode(), T.GetLayer(); out = []
    for k in {u for c in cells(T, 300000) for u in G[c]}:
        o = ITEM[k]
        if o.Type() != ARC or o.GetNetCode() != nc or o.GetLayer() != l: continue
        E = [o.GetStart(), o.GetEnd()]
        if not any(T.HitTest(e, 0) for e in E): continue
        def loose(e):
            return not any(ITEM[u].GetNetCode() == nc and u != k and ITEM[u].Type() != VIA and ITEM[u].IsOnLayer(l) and hasattr(ITEM[u], 'GetStart') and P(e) in (P(ITEM[u].GetStart()), P(ITEM[u].GetEnd())) and ITEM[u].Type() != ARC for u in G[(e.x // CELL, e.y // CELL)])
        if all(loose(e) for e in E): out.append(o)
    return out
def mirror_arcs(nc, l, x, y, w):
    """at a T with one rounding only: the other one, mirrored about the branch"""
    near = [ITEM[u] for c in [(a, d) for a in range(x // CELL - 1, x // CELL + 2) for d in range(y // CELL - 1, y // CELL + 2)] for u in G[c]]
    tr = [o for o in {uid(o): o for o in near}.values() if o.Type() == pcbnew.PCB_TRACE_T and o.GetNetCode() == nc and o.GetLayer() == l]
    ar = [o for o in {uid(o): o for o in near}.values() if o.Type() == ARC and o.GetNetCode() == nc and o.GetLayer() == l and max(math.dist(P(e), (x, y)) for e in (o.GetStart(), o.GetEnd())) < 600000]
    br = [o for o in tr if (x, y) in (P(o.GetStart()), P(o.GetEnd()))]; n = 0
    for o in br:
        e = o.GetEnd() if P(o.GetStart()) == (x, y) else o.GetStart(); L = math.dist(P(e), (x, y))
        if L < 1000: continue
        u = ((e.x - x) / L, (e.y - y) / L)
        m = lambda v: pcbnew.VECTOR2I(*(round(z) for z in (lambda k: (x + 2 * k * u[0] - (v.x - x), y + 2 * k * u[1] - (v.y - y)))((v.x - x) * u[0] + (v.y - y) * u[1])))
        on = [a for a in ar if min(abs((q.x - x) * u[1] - (q.y - y) * u[0]) for q in (a.GetStart(), a.GetEnd())) < 2000 and max((q.x - x) * u[0] + (q.y - y) * u[1] for q in (a.GetStart(), a.GetEnd())) > 10000]
        if len(on) != 1: continue
        a = on[0]; far = m(max((a.GetStart(), a.GetEnd()), key=lambda q: abs((q.x - x) * u[1] - (q.y - y) * u[0])))
        if not any(q.HitTest(far, 0) and abs(q.GetWidth() - w) < 1 for q in tr): continue
        z = pcbnew.PCB_ARC(b); z.SetStart(m(a.GetStart())); z.SetMid(m(a.GetMid())); z.SetEnd(m(a.GetEnd())); z.SetWidth(a.GetWidth()); z.SetLayer(l); z.SetNet(a.GetNet())
        if not gaps(z): b.Add(z); put(z); n += 1
    return n

# ---- local re-route: the stretch round a step is replaced by one with fewer corners
D8 = [(math.cos(math.radians(45 * k)), math.sin(math.radians(45 * k))) for k in range(8)]
def chain(t, reach=7e6):
    T = ITEM[t]; nc, l = T.GetNetCode(), T.GetLayer(); w = T.GetWidth()
    near = {u: ITEM[u] for c in {(x, y) for x0, y0 in cells(T) for x in range(x0 - 9, x0 + 10) for y in range(y0 - 9, y0 + 10)} for u in G[c] if ITEM[u].GetNetCode() == nc}
    tk = {u: o for u, o in near.items() if o.Type() in (pcbnew.PCB_TRACE_T, ARC) and o.GetLayer() == l}; ends = collections.defaultdict(set)
    for u, o in tk.items(): ends[P(o.GetStart())].add(u); ends[P(o.GetEnd())].add(u)
    hard = [P(o.GetPosition()) for o in near.values() if o.Type() == VIA and o.IsOnLayer(l)]; pads = [p for p in PADS[nc] if p.IsOnLayer(l)]
    def joins(o, frm):                                                                  # nearest foreign end in the middle of this track
        a, c = P(o.GetStart()), P(o.GetEnd()); r = [math.dist(frm, p) for p in [*ends, *hard] if p not in (a, c) and o.HitTest(pcbnew.VECTOR2I(*p), 0)]
        return min(r) if r else None
    def walk(p):
        V = []; used = {t}; go = 0; cur = t
        while True:
            nxt = ends[p] - {cur}
            if len(nxt) != 1 or p in hard or any(q.HitTest(pcbnew.VECTOR2I(*p)) for q in pads) or go > reach: V.append(p); return V, used, (p in hard or bool(len(nxt) != 1) or any(q.HitTest(pcbnew.VECTOR2I(*p)) for q in pads))
            u = next(iter(nxt)); o = tk[u]; e = P(o.GetEnd()) if P(o.GetStart()) == p else P(o.GetStart())
            if u in used or o.GetWidth() != w: V.append(p); return V, used, True
            if o.Type() == ARC:
                if joins(o, p) is not None: V.append(p); return V, used, True
                c, m, R = P(o.GetCenter()), P(o.GetMid()), o.GetRadius(); half = math.radians(abs(o.GetAngle().AsDegrees())) / 2
                if half > 1.4: V.append(p); return V, used, True
                k = 1 / math.cos(half); V.append((c[0] + (m[0] - c[0]) * k, c[1] + (m[1] - c[1]) * k))
            else:
                j = joins(o, p)
                if j is not None:
                    L = math.dist(p, e); V += [p, (p[0] + (e[0] - p[0]) * j / L, p[1] + (e[1] - p[1]) * j / L)]; V.append(('cut', u, e)); used.add(u); return V, used, True
                V.append(p)
            used.add(u); go += math.dist(p, e); p, cur = e, u
    a, ua, _ = walk(P(T.GetStart())); c, uc, _ = walk(P(T.GetEnd()))
    if joins(T, P(T.GetStart())) is not None: return None
    cut = [x for x in (a[-1], c[-1]) if x[0] == 'cut']; a = [x for x in a if x[0] != 'cut']; c = [x for x in c if x[0] != 'cut']
    if cut and len({x[1] for x in cut}) < len(cut): return None
    V = a[::-1] + c; W = [V[0]]; ks = None; sa, se = P(T.GetStart()), P(T.GetEnd())
    for i in range(1, len(V)):
        if math.dist(V[i], W[-1]) > 50: W.append(V[i])
    X = [W[0]]
    for i in range(1, len(W) - 1):
        u, v = (W[i][0] - X[-1][0], W[i][1] - X[-1][1]), (W[i + 1][0] - W[i][0], W[i + 1][1] - W[i][1])
        if abs(u[0] * v[1] - u[1] * v[0]) > .003 * math.hypot(*u) * math.hypot(*v) or u[0] * v[0] + u[1] * v[1] < 0: X.append(W[i])
    X.append(W[-1]); mid = ((sa[0] + se[0]) / 2, (sa[1] + se[1]) / 2)
    ks = min(range(len(X) - 1), key=lambda i: seg_d(mid, X[i], X[i + 1]))
    return X, ks, [tk[u] for u in ua | uc], cut, l, w
def seg_d(p, a, c):
    L = math.dist(a, c)
    if L == 0: return math.dist(p, a)
    k = max(0, min(1, ((p[0] - a[0]) * (c[0] - a[0]) + (p[1] - a[1]) * (c[1] - a[1])) / L / L)); return math.dist(p, (a[0] + (c[0] - a[0]) * k, a[1] + (c[1] - a[1]) * k))
def lay(X, l, w, like, rad=(500000, 400000, 300000, 200000, 150000, 100000, 60000)):
    """tracks and tangent arcs along the corners X"""
    n = len(X); L = [math.dist(X[i], X[i + 1]) for i in range(n - 1)]; cut = [0] * n; R = [0] * n; out = []
    for i in range(1, n - 1):
        u, v = [((X[j + 1][0] - X[j][0]) / L[j], (X[j + 1][1] - X[j][1]) / L[j]) for j in (i - 1, i)]; turn = math.acos(max(-1, min(1, u[0] * v[0] + u[1] * v[1])))
        room = min(L[i - 1] * (.48 if i > 1 else .9), L[i] * (.48 if i < n - 2 else .9))
        for r in rad:
            if r * math.tan(turn / 2) <= room: R[i] = r; cut[i] = r * math.tan(turn / 2); break
    V = lambda q: pcbnew.VECTOR2I(round(q[0]), round(q[1])); prev = V(X[0])
    def item(k, *q):
        o = k(b); o.SetStart(q[0]); o.SetEnd(q[-1]); o.SetWidth(w); o.SetLayer(l); o.SetNet(like.GetNet())
        if len(q) == 3: o.SetMid(q[1])
        out.append(o)
    for i in range(1, n):
        u = ((X[i][0] - X[i - 1][0]) / L[i - 1], (X[i][1] - X[i - 1][1]) / L[i - 1])
        e = V((X[i][0] - u[0] * cut[i], X[i][1] - u[1] * cut[i]))
        if P(prev) != P(e): item(pcbnew.PCB_TRACK, prev, e)
        prev = e
        if i < n - 1 and R[i]:
            v = ((X[i + 1][0] - X[i][0]) / L[i], (X[i + 1][1] - X[i][1]) / L[i]); s2 = V((X[i][0] + v[0] * cut[i], X[i][1] + v[1] * cut[i]))
            z = (v[0] - u[0], v[1] - u[1]); h = math.hypot(*z); half = math.acos(max(-1, min(1, u[0] * v[0] + u[1] * v[1]))) / 2; k = R[i] / math.cos(half) - R[i]
            item(pcbnew.PCB_ARC, e, V((X[i][0] + z[0] / h * k, X[i][1] + z[1] / h * k)), s2); prev = s2
    return out
def ok_shape(X):
    for i in range(1, len(X) - 1):
        u, v = (X[i][0] - X[i - 1][0], X[i][1] - X[i - 1][1]), (X[i + 1][0] - X[i][0], X[i + 1][1] - X[i][1])
        if (u[0] * v[0] + u[1] * v[1]) < -.01 * math.hypot(*u) * math.hypot(*v): return False
    return all(math.dist(X[i], X[i + 1]) > (250000 if 0 < i < len(X) - 2 else 100000) for i in range(len(X) - 1))
def bent(X): return sum(1 for i in range(1, len(X) - 1) if abs((X[i][0] - X[i - 1][0]) * (X[i + 1][1] - X[i][1]) - (X[i][1] - X[i - 1][1]) * (X[i + 1][0] - X[i][0])) > .003 * math.dist(X[i], X[i - 1]) * math.dist(X[i], X[i + 1]))
def clean(X):
    Y = [X[0]]
    for i in range(1, len(X) - 1):
        if math.dist(X[i], Y[-1]) < 50: continue
        u, v = (X[i][0] - Y[-1][0], X[i][1] - Y[-1][1]), (X[i + 1][0] - X[i][0], X[i + 1][1] - X[i][1])
        if abs(u[0] * v[1] - u[1] * v[0]) > .003 * math.hypot(*u) * math.hypot(*v) or u[0] * v[0] + u[1] * v[1] < 0: Y.append(X[i])
    if math.dist(X[-1], Y[-1]) > 50 or len(Y) == 1: Y.append(X[-1])
    return Y
def reroute(t):
    C = chain(t)
    if C is None: return 'joined in the middle'
    X, k, items, cut, l, w = C; like = ITEM[t]; cand = {}; n = len(X)
    pts = lambda i, far: [X[i]] + [(X[i][0] + (X[i + 1][0] - X[i][0]) * s / math.dist(X[i], X[i + 1]), X[i][1] + (X[i + 1][1] - X[i][1]) * s / math.dist(X[i], X[i + 1])) for s in np.arange(50000, math.dist(X[i], X[i + 1]), 50000)] + [X[i + 1]]
    for i in range(max(0, k - 5), k + 1):
        for j in range(k, min(n - 1, k + 6)):
            if i == j: continue
            a0, a1, c0, c1 = X[i], X[i + 1], X[j], X[j + 1]; e = (c1[0] - c0[0], c1[1] - c0[1])
            for A in pts(i, 0):
                for d in D8:
                    q = d[0] * e[1] - d[1] * e[0]
                    if abs(q) < 1e-6 * math.hypot(*e): continue
                    s = ((c0[0] - A[0]) * e[1] - (c0[1] - A[1]) * e[0]) / q; m = ((c0[0] - A[0]) * d[1] - (c0[1] - A[1]) * d[0]) / q
                    if s < -1 or not -1e-6 <= m <= 1 + 1e-6: continue
                    Y = clean([*X[:i + 1], A, (A[0] + d[0] * s, A[1] + d[1] * s), *X[j + 1:]])
                    if bent(Y) < bent(X) and ok_shape(Y): cand[tuple((round(q[0]), round(q[1])) for q in Y)] = Y
    ln = lambda Y: sum(math.dist(Y[i], Y[i + 1]) for i in range(len(Y) - 1))
    if not cand: return 'no simpler path'
    best = None; tries = 0
    old = {}
    for o in items:
        for g, v in gaps(o).items(): old[g] = min(v, old.get(g, 9e9))
    L0 = ln(X)
    for Y in sorted(cand.values(), key=lambda Y: bent(Y) * 400000 + abs(ln(Y) - L0) + max(min(seg_d(p, Y[i], Y[i + 1]) for i in range(len(Y) - 1)) for p in X) - .3 * min(math.dist(Y[i], Y[i + 1]) for i in range(len(Y) - 1)))[:400]:
        if ln(Y) > L0 + 300000: continue
        N = lay(Y, l, w, like); bad = [(round(g / 1e6, 3), ITEM[q[0]].GetNetname().split('/')[-1]) for o in N for q, g in gaps(o).items() if g < old.get(q, 9e9) - 2000]
        if bad:
            g = min(bad); best = g if best is None or g[0] > best[0] else best
            if g[0] < NEAR or tries > 25: continue
            tries += 1; moved = []; good = False
            [take(o) for o in items]; [put(o) for o in N]
            for _ in range(5):
                now = [(o, k, v) for o in N for k, v in gaps(o).items() if v < old.get(k, 9e9) - 2000]
                if not now: good = True; break
                o, k, v = min(now, key=lambda z: z[2])
                x = push(o, k[0], min(rule(o, ITEM[k[0]], k[1]), old.get(k, 9e9)), DEEP) if len(k) == 2 and k[1] >= 0 else None
                if x is None: break
                moved = x + moved
            [take(o) for o in N]; [put(o) for o in items]
            if not good: restore(moved); continue
            area.extend((o.GetNetname(), z.x / 1e6, z.y / 1e6) for o, *q in moved for z in q)
        for _, u, e in cut:                                                               # the rest of a track cut at a join
            o = ITEM[u]; z = min((X[0], X[-1]), key=lambda q: seg_d(q, P(o.GetStart()), P(o.GetEnd()))); N.append(lay([z, e], l, w, like)[0]) if math.dist(z, e) > 50 else None
        for o in items: take(o); b.Remove(o); KEEP.append(o); area.extend((o.GetNetname(), q.x / 1e6, q.y / 1e6) for q in (COPY(o.GetStart()), COPY(o.GetEnd())))
        for o in N: b.Add(o); put(o); area.extend((o.GetNetname(), q.x / 1e6, q.y / 1e6) for q in (COPY(o.GetStart()), COPY(o.GetEnd())))
        return None
    return 'simpler path: gap %.3f mm to %s' % best if best else 'simpler path is longer'

import re
cellr = []
for f in b.GetFootprints():
    m = re.fullmatch(r'R(\d+)19', f.GetReference())
    if m and any(p.GetNetname().endswith('/F') for p in f.Pads()):
        p = next(p for p in f.Pads() if p.GetNetname().endswith('/F')); x = 12500 if f.GetLayer() == pcbnew.F_Cu else -12500
        res = nudge([(f.GetReference(), x, 0), ('R' + m[1] + '11', x, 0)]); cellr.append((f.GetReference(), res))
for sd, t, q, r in steps():
    if t in ITEM and abs(sd - 25000) < 300:
        T = ITEM[t]
        for p in PADS[T.GetNetCode()]:
            f = p.GetParentFootprint()
            if f.GetReference().startswith('R') and any(p.HitTest(z) for o in (q, r) if o in ITEM for z in (ITEM[o].GetStart(), ITEM[o].GetEnd())) and math.dist(P(p.GetPosition()), P(T.GetStart())) < 1e6:
                y = {P(ITEM[o].GetStart())[1] for o in (q, r) if o in ITEM} - {p.GetPosition().y}
                if len(y) == 1: cellr.append((f.GetReference(), nudge([(f.GetReference(), 0, y.pop() - p.GetPosition().y)]))); break
print('resistors moved', sum(r is None for _, r in cellr), 'refused', [x for x in cellr if x[1]])

for rnd in range(6):
    n0 = len(done)
    for side, t, q, r in steps():
        if not (t in ITEM and q in ITEM and r in ITEM) or (rnd and False): continue
        T = ITEM[t]; s = P(T.GetStart()); tag = (T.GetNetname(), T.GetLayer(), *s)
        l, w, nc = T.GetLayer(), T.GetWidth(), T.GetNetCode(); off = bare(t); [take(o) for o in off]
        res = attempt(side, t, q, r)
        if isinstance(res, str):
            [put(o) for o in off]
            if rnd == 0: left[tag] = (round(side / 1e6, 3), res); continue
            how = reroute(t)
            if how: left[tag] = (round(side / 1e6, 3), res + '; ' + how); continue
            left.pop(tag, None); done.append((tag[0], b.GetLayerName(l), round(side / 1e6, 3), round(s[0] / 1e6, 3), round(s[1] / 1e6, 3), 'path')); continue
        for o in off: b.Remove(o); KEEP.append(o)
        left.pop(tag, None); mv, save, net = res
        for o, *z in save:
            for p in (z if o.Type() != VIA else [z[0]]): area.append((o.GetNetname(), p.x / 1e6, p.y / 1e6))
        done.append((T.GetNetname(), b.GetLayerName(T.GetLayer()), round(side / 1e6, 3), round(s[0] / 1e6, 3), round(s[1] / 1e6, 3), len(mv)))
        spots = [P(e) for o in (T, ITEM[q], ITEM[r]) for e in (o.GetStart(), o.GetEnd())]; merge(t, q, r)
        if off: [mirror_arcs(nc, l, *z, w) for z in set(spots)]
    print('round', rnd + 1, 'straightened', len(done) - n0, 'left', len(steps()), flush=True)
    if rnd and len(done) == n0: break
now = {(ITEM[t].GetNetname(), ITEM[t].GetLayer(), *P(ITEM[t].GetStart())): sd for sd, t, *_ in steps()}
rest = [(k[0].split('/')[-1], b.GetLayerName(k[1]), round(k[2] / 1e6, 3), round(k[3] / 1e6, 3), round(sd / 1e6, 3), left.get(k, (0, '?'))[1]) for k, sd in now.items()]
# ---- teardrops of moved copper
A = collections.defaultdict(list); nd = 0
for n, x, y in area: A[n].append((x, y))
for z in list(b.Zones()):
    if z.IsTeardropArea() and z.GetNetname() in A:
        q = z.GetBoundingBox()
        if any(q.GetLeft() / 1e6 - .3 < x < q.GetRight() / 1e6 + .3 and q.GetTop() / 1e6 - .3 < y < q.GetBottom() / 1e6 + .3 for x, y in A[z.GetNetname()]): b.Remove(z); KEEP.append(z); nd += 1
b.Save(sys.argv[2]); print('done', len(done), 'left', len(rest), 'teardrops taken off', nd)
json.dump(dict(done=done, left=rest, nets=sorted({n.split('/')[-1] for n in A}), area={n: v for n, v in A.items()}), open(sys.argv[3] if len(sys.argv) > 3 else sys.argv[2] + '.steps.json', 'w'), ensure_ascii=False)
