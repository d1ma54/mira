#!/usr/bin/env python3
"""tees.py BOARD [OUT.json] : T-joints of tracks whose corners are not rounded on both sides (28.12.2026, asked by the project manager).
A joint is any place where one track ends on another of the same net: at its end, in its middle, in a via or in a pad; also an arc that leaves a
straight track to one side only (`one side`). A corner counts as rounded when there is copper just outside it: an arc, a teardrop, a pad, a via."""
import sys, math, json, collections, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); P = lambda v: (v.x, v.y); TR, AR = pcbnew.PCB_TRACE_T, pcbnew.PCB_ARC_T; CELL = 2000000
by = collections.defaultdict(list); G = collections.defaultdict(list)      # G: copper of a net on a layer, by cells
def cells(x0, y0, x1, y1): return ((i, j) for i in range(int(x0) // CELL, int(x1) // CELL + 1) for j in range(int(y0) // CELL, int(y1) // CELL + 1))
def put(n, l, o, q):
    for c in cells(q.GetLeft(), q.GetTop(), q.GetRight(), q.GetBottom()): G[n, l, c].append(o)
CU = list(b.GetEnabledLayers().CuStack())
for t in b.GetTracks():
    t = t.Cast()
    if t.GetNetCode() <= 0: continue
    if t.Type() != pcbnew.PCB_VIA_T: by[t.GetNetCode(), t.GetLayer()].append(t)
    for l in CU:
        if t.IsOnLayer(l): put(t.GetNetCode(), l, t, t.GetBoundingBox())
for f in b.GetFootprints():
    for p in f.Pads():
        for l in CU:
            if p.IsOnLayer(l): put(p.GetNetCode(), l, p, p.GetBoundingBox())
for z in b.Zones():
    for l in CU:
        if z.IsOnLayer(l) and z.HasFilledPolysForLayer(l): put(z.GetNetCode(), l, z, z.GetBoundingBox())
def hits(n, l, q, kinds=None):
    v = pcbnew.VECTOR2I(round(q[0]), round(q[1])); out = []
    for o in G[n, l, (v.x // CELL, v.y // CELL)]:
        if o.Type() == pcbnew.PCB_ZONE_T: h = o.HitTestFilledArea(l, v, 0)
        else: h = o.HitTest(v)
        if h: out.append(o)
    return out
def leave(t, p):      # unit vector out of p along t
    s, e = P(t.GetStart()), P(t.GetEnd())
    if t.Type() == AR:
        c, m = P(t.GetCenter()), P(t.GetMid()); d = (-(p[1] - c[1]), p[0] - c[0]); d = d if d[0] * (m[0] - p[0]) + d[1] * (m[1] - p[1]) > 0 else (-d[0], -d[1])
    else: o = e if math.dist(p, s) < math.dist(p, e) else s; d = (o[0] - p[0], o[1] - p[1])
    L = math.hypot(*d); return (d[0] / L, d[1] / L) if L else None
def corner(n, l, C, u, v, wu, wv):      # is there copper just outside the corner between branches u and v at C
    phi = math.acos(max(-1, min(1, u[0] * v[0] + u[1] * v[1]))); w = min(wu, wv)
    # the point where the two inner edges meet, then .12 w further along the middle line
    s = math.sin(phi); q = ((u[0] * wv / 2 + v[0] * wu / 2) / s, (u[1] * wv / 2 + v[1] * wu / 2) / s); L = math.hypot(*q); f = 1 + .12 * w / L; return bool(hits(n, l, (C[0] + q[0] * f, C[1] + q[1] * f)))
out = []
for (n, l), I in by.items():
    name = I[0].GetNetname().split('/')[-1]; ln = b.GetLayerName(l); E = collections.defaultdict(list); K = lambda p: (round(p[0] / 4000), round(p[1] / 4000)); done = set(); grid = collections.defaultdict(list)
    for t in I:
        if t.Type() == TR:
            q = t.GetBoundingBox()
            for c in cells(q.GetLeft(), q.GetTop(), q.GetRight(), q.GetBottom()): grid[c].append(t)
    for t in I:
        for p in (P(t.GetStart()), P(t.GetEnd())): E[K(p)].append((t, p))
    for k, L0 in E.items():
        if k in done: continue
        p = L0[0][1]; L = [x for i in (-1, 0, 1) for j in (-1, 0, 1) for x in E.get((k[0] + i, k[1] + j), []) if math.dist(x[1], p) < 3000]
        done |= {K(x[1]) for x in L}; D = [(leave(t, q), t) for t, q in L]; thru = False
        for t in grid[int(p[0]) // CELL, int(p[1]) // CELL]:
            a, e = P(t.GetStart()), P(t.GetEnd()); M = math.dist(a, e)
            if M < 6000 or min(math.dist(a, p), math.dist(e, p)) < 3000: continue
            u = ((e[0] - a[0]) / M, (e[1] - a[1]) / M); s = (p[0] - a[0]) * u[0] + (p[1] - a[1]) * u[1]
            if 0 < s < M and abs((p[0] - a[0]) * u[1] - (p[1] - a[1]) * u[0]) < 2500: D += [(u, t), ((-u[0], -u[1]), t)]
        U = []
        for d, t in D:
            if d is None or t.GetLength() < 30000 and t.Type() == TR: continue
            if not any(d[0] * u[0] + d[1] * u[1] > .985 and t.Type() == t2.Type() for u, t2 in U): U.append((d, t))
        if len(U) < 3: continue
        where = 'via' if any(o.Type() == pcbnew.PCB_VIA_T for o in hits(n, l, p)) else 'pad' if any(o.Type() == pcbnew.PCB_PAD_T for o in hits(n, l, p)) else 'free'
        U.sort(key=lambda q: math.atan2(q[0][1], q[0][0])); bad = []
        for i, (u, t) in enumerate(U):
            v, t2 = U[(i + 1) % len(U)]; a = math.degrees((math.atan2(v[1], v[0]) - math.atan2(u[1], u[0])) % (2 * math.pi))
            if 20 < a < 170 and not corner(n, l, p, u, v, t.GetWidth(), t2.GetWidth()): bad.append(round(a))
        if bad: out.append(dict(kind='sharp', net=name, layer=ln, x=p[0] / 1e6, y=p[1] / 1e6, at=where, corners=bad, dirs=[round(math.degrees(math.atan2(u[1], u[0]))) % 360 for u, _ in U], w=[t.GetWidth() / 1e6 for _, t in U], len=[round(t.GetLength() / 1e6, 2) for _, t in U]))
        # an arc tangent to a straight track that goes on behind it
        for u, t in U:
            if t.Type() != AR or t.GetLength() < 150000: continue
            if not any(t2.Type() == TR and u[0] * v[0] + u[1] * v[1] < -.985 for v, t2 in U) or not any(t2.Type() == TR and u[0] * v[0] + u[1] * v[1] > .985 for v, t2 in U): continue
            q = P(t.GetEnd()) if math.dist(P(t.GetStart()), p) < 3000 else P(t.GetStart()); v = leave(t, q); cr = u[0] * v[1] - u[1] * v[0]
            if abs(cr) < .3: continue
            s = ((q[0] - p[0]) * v[1] - (q[1] - p[1]) * v[0]) / cr; C = (p[0] + u[0] * s, p[1] + u[1] * s); stem = (-v[0], -v[1])      # C: where the two straight lines cross
            m = (q[0] - C[0], q[1] - C[1]); M = math.hypot(*m); stem = (m[0] / M, m[1] / M)
            on = [t2 for t2 in hits(n, l, (C[0] + u[0] * t.GetWidth(), C[1] + u[1] * t.GetWidth())) if t2.Type() == TR]
            if on and not corner(n, l, C, u, stem, t.GetWidth(), t.GetWidth()): out.append(dict(kind='one side', net=name, layer=ln, x=C[0] / 1e6, y=C[1] / 1e6, at='', corners=[round(math.degrees(math.acos(max(-1, min(1, u[0] * stem[0] + u[1] * stem[1])))))], dirs=[], w=[t.GetWidth() / 1e6], len=[round(t.GetRadius() / 1e6, 2)]))
json.dump(out, open(sys.argv[2], 'w')) if len(sys.argv) > 2 else None
print('joints not rounded', len(out), dict(collections.Counter((o['kind'], o['at']) for o in out)))
