#!/usr/bin/env python3
"""dump.py BOARD OUT.txt [--box x0 y0 x1 y1] : courses that lie wholly below y1 stay as they are; the board as plain numbers for ortho.cpp (30.12.2026).
Every signal net is cut into units: the course between two hard points (pad, via inside a pad, joint). Vias on the way belong to the unit and may move.
Supplies, ground, low-current nets and LVDS pairs are obstacles only."""
import sys, math, json, collections, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); OUT = sys.argv[2]; BOX = tuple(map(float, sys.argv[sys.argv.index('--box') + 1:sys.argv.index('--box') + 5])) if '--box' in sys.argv else (0, 0, 200, 46.9)
VT, AT = pcbnew.PCB_VIA_T, pcbnew.PCB_ARC_T; P = lambda v: (v.x / 1e6, v.y / 1e6); LN = ['F.Cu', 'In1.Cu', 'In4.Cu', 'In6.Cu', 'B.Cu']; LI = [b.GetLayerID(l) for l in LN]; IX = {l: i for i, l in enumerate(LI)}
crt = lambda r: b.FindFootprintByReference(r).GetCourtyard(b.FindFootprintByReference(r).GetLayer() == pcbnew.F_Cu and pcbnew.F_CrtYd or pcbnew.B_CrtYd).BBox()
bx = lambda q: (q.GetLeft() / 1e6, q.GetTop() / 1e6, q.GetRight() / 1e6, q.GetBottom() / 1e6)
U201 = crt('U201'); ADC = [crt(r) for r in ('U401', 'U501', 'U301', 'U302')]
def cpoly(r): f = b.FindFootprintByReference(r); return f.GetCourtyard(pcbnew.F_CrtYd if f.GetLayer() == pcbnew.F_Cu else pcbnew.B_CrtYd)
ADP = [cpoly(r) for r in ('U401', 'U501', 'U301', 'U302')]
opt = lambda k: sys.argv[sys.argv.index(k) + 1].split(',') if k in sys.argv else []
ALSO = opt('--also')                                      # nets whose units may move although they lie wholly below the box
NEW = collections.defaultdict(list)                       # nets laid from nothing: --new NET=pad-pad,NET=pad-pad ; their old tracks and vias go
for z in opt('--new'): NEW[z.split('=')[0]].append(z.split('=')[1].split('-'))
NETS = {}; nid = lambda n: NETS.setdefault(n, len(NETS)); CL = {}
for n, i in b.GetNetInfo().NetsByName().items(): CL[str(n)] = str(i.GetNetClassName())
FIX = sys.argv[sys.argv.index('--fixed') + 1].split(',') if '--fixed' in sys.argv else []
LV = [n for n in CL if CL[n] == 'LVDS' or __import__('re').search(r'/(S[AB]_(D[PN]\d|DCO_|FCO_|CLK_)|TX\d_|RX\d_|TRIG_|LINK_CLK_)', n)]
def kind(n):   # 0 other 1 low-current 2 supply or ground or OUT 3 DAC bus
    c = CL.get(n, ''); return 1 if 'LowCurrent' in c else 2 if 'Power' in c or n == 'GND' or n.endswith('/OUT') else 3 if 'DAC_Bus' in c else 0
T = collections.defaultdict(list); O = []
def mask(o): return sum(1 << i for i, l in enumerate(LI) if o.IsOnLayer(l))
def obst(o, m, net, geo, via=0, pad=0):   # via 1 through 2 micro
    q = o.GetBoundingBox(); O.append((geo, m, nid(net), kind(net), via, pad, int(q.Intersects(U201)), int(via == 1 and any(z.Collide(o.GetPosition(), o.GetWidth(o.TopLayer()) // 2 - 10000) for z in ADP))))
def arcpts(t, k=None):
    o, s, e = P(t.GetCenter()), P(t.GetStart()), P(t.GetEnd()); r = math.dist(o, s); A = math.atan2(s[1] - o[1], s[0] - o[0]); D = t.GetAngle().AsRadians(); k = k or max(2, int(abs(D) / .3)); return [s] + [(o[0] + r * math.cos(A + D * i / k), o[1] + r * math.sin(A + D * i / k)) for i in range(1, k)] + [e]
def tang(a):
    s, e, o = P(a.GetStart()), P(a.GetEnd()), P(a.GetCenter()); u, v = (-(s[1] - o[1]), s[0] - o[0]), (-(e[1] - o[1]), e[0] - o[0]); d = u[0] * v[1] - u[1] * v[0]
    k = ((e[0] - s[0]) * v[1] - (e[1] - s[1]) * v[0]) / d; return (s[0] + u[0] * k, s[1] + u[1] * k)
for p in b.GetPads():
    m = mask(p)
    if not m: continue
    q = p.GetEffectivePolygon(next(l for l in LI if p.IsOnLayer(l)), pcbnew.ERROR_INSIDE).Outline(0); pts = [P(q.CPoint(i)) for i in range(q.PointCount())]
    x = [a for a, _ in pts]; y = [c for _, c in pts]; X, Y = (min(x), max(x)), (min(y), max(y)); r = min(p.GetRoundRectCornerRadius() / 1e6 if p.GetShape() == pcbnew.PAD_SHAPE_ROUNDRECT else 0, .2); r = min(X[1] - X[0], Y[1] - Y[0]) / 2 if p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE else r
    obst(p, m, p.GetNetname(), ('r', X[0] + r, Y[0] + r, X[1] - r, Y[1] - r, r), pad=1)
for z in b.Zones():
    if z.IsTeardropArea() or z.GetIsRuleArea() or z.GetNetname() == 'GND': continue
    for l in LI:
        if z.IsOnLayer(l):
            q = z.Outline().Outline(0); O.append((('z', [P(q.CPoint(i)) for i in range(q.PointCount())]), 1 << IX[l], nid(z.GetNetname()), 2, 0, 0, 0, 0))
for t in b.GetTracks(): T[t.GetNetname()].append(t)
EDGE = []
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts:
        z = [P(d.GetStart()), P(d.GetEnd())] if d.GetShape() != pcbnew.SHAPE_T_ARC else arcpts(type('A', (), dict(GetCenter=d.GetCenter, GetStart=d.GetStart, GetEnd=d.GetEnd, GetAngle=d.GetArcAngle))(), 8); EDGE += list(zip(z, z[1:]))
UN = []; IDS = []; skipped = collections.Counter()
PADS = {p.GetParentFootprint().GetReference() + '.' + p.GetNumber(): p for p in b.GetPads()}
for n, ts in T.items():
    if n.split('/')[-1] in NEW:
        used = set()
        sh = n.split('/')[-1]; pp = [p for p in b.GetPads() if p.GetNetname() == n]; inp = lambda q: any(p.HitTest(q) for p in pp); kv = [t for t in ts if t.Type() == VT and inp(t.GetPosition())]; keep = kv + [t for t in ts if t.IsLocked() and t.Type() != VT] + [t for t in ts if t.Type() not in (VT, AT) and not t.IsLocked() and any(all(p.IsOnLayer(t.GetLayer()) and p.HitTest(q) for q in (t.GetStart(), t.GetEnd())) for p in pp) and t.GetLength() < 600000]; [used.add(id(t)) for t in ts if t not in keep]; al = [t.m_Uuid.AsString() for t in ts if t not in keep]
        for i, (a, c) in enumerate(NEW[sh]):
            a, c = PADS[a], PADS[c]; assert a.GetNetname() == n == c.GetNetname(), n; A, C = P(a.GetPosition()), P(c.GetPosition()); la, lc = [next(i for i in range(5) if m >> i & 1) for m in (mask(a), mask(c))]; q = [(la, *A), (la, A[0], C[1])] + ([(lc, A[0], C[1])] if la != lc else []) + [(lc, *C)]
            UN.append((nid(n), .1, kind(n), A, mask(a), C, mask(c), q, [], [], [])); IDS.append(dict(net=n, w=.1, ids=al if not i else [], fillets=[], cut=0, new=1))
        for t in keep:
            if t.Type() == VT: obst(t, mask(t), n, ('c', *P(t.GetPosition()), *P(t.GetPosition()), t.GetWidth(t.TopLayer()) / 2e6), via=1 if t.GetViaType() == pcbnew.VIATYPE_THROUGH else 2)
            elif t.GetLayer() in IX: obst(t, 1 << IX[t.GetLayer()], n, ('c', *P(t.GetStart()), *P(t.GetEnd()), t.GetWidth() / 2e6))
        continue
    tr = [t for t in ts if t.Type() != VT]; vs = [t for t in ts if t.Type() == VT]; hard = kind(n) in (1, 2) or n in LV or not n or max([t.GetWidth() for t in tr] or [0]) >= 290000 or any(k in n.split('/')[-1] for k in ('AVCC', '+3V', '+1V', '+2V', '+5V'))
    used = set()
    if not hard:
        pads = [p for p in b.GetPads() if p.GetNetname() == n]; hubs = []                       # (x, y, mask, shape test)
        for p in pads: hubs.append([P(p.GetPosition()), mask(p), p, []])
        free = []; fixv = []
        for v in vs:
            h = next((h for h in hubs if h[2].HitTest(v.GetPosition()) and h[1] & mask(v)), None)
            if h and math.dist(h[0], P(v.GetPosition())) < .03: h[1] |= mask(v)
            elif h: fixv.append(v)                                                             # on a pad but not in its middle: it holds the pad, so it stays
            else: free.append(v)
        nodes = [];                                                                            # [x, y, layermask, hub index or None, via]
        for h in hubs: nodes.append([h[0], h[1], 'pad', h[2]])
        for v in free: nodes.append([P(v.GetPosition()), mask(v), 'via', v])
        for v in fixv: nodes.append([P(v.GetPosition()), mask(v), 'fix', v])
        def node(q, l, w):
            best = None
            for i, k in enumerate(nodes):
                if not k[1] >> l & 1: continue
                d = math.dist(k[0], q)
                if k[2] == 'pt' and d < .006: return i
                if k[2] in ('via', 'fix') and d < .05: return i
                if k[2] == 'pad' and k[3].IsOnLayer(LI[l]) and k[3].HitTest(pcbnew.VECTOR2I(int(q[0] * 1e6), int(q[1] * 1e6))): return i
                if k[2] == 'pad' and d < .05: return i
            nodes.append([q, 1 << l, 'pt', None]); return len(nodes) - 1
        # joints: an end of one track in the middle of another cuts it
        E = []; fil = []
        ends = [(P(q), IX[t.GetLayer()], t) for t in tr if t.GetLayer() in IX for q in (t.GetStart(), t.GetEnd())]
        LONE = collections.defaultdict(list)                                                   # ends that meet nothing end to end: they lie on the copper of another track
        for q, m, o in ends:
            if not any(m2 == m and o2 is not o and math.dist(q, z) < .006 for z, m2, o2 in ends) and not any(k[1] >> m & 1 and k[2] in ('via', 'fix', 'pad') and math.dist(k[0], q) < .05 for k in nodes) and not any(p.IsOnLayer(LI[m]) and p.HitTest(pcbnew.VECTOR2I(int(q[0] * 1e6), int(q[1] * 1e6))) for p in pads): LONE[id(o)].append(q)
        for t in tr:
            if t.GetLayer() not in IX: continue
            l = IX[t.GetLayer()]; a, c = P(t.GetStart()), P(t.GetEnd())
            if t.Type() == AT:
                def loose(q): return not any(m == l and o.Type() != AT and math.dist(q, z) < .006 for z, m, o in ends) and any(o is not t and o.Type() != AT and o.GetLayer() == t.GetLayer() and o.HitTest(pcbnew.VECTOR2I(int(q[0] * 1e6), int(q[1] * 1e6)), 0) for o in tr)
                if loose(a) and loose(c): fil.append(t); continue
                ang = abs(t.GetAngle().AsDegrees()); mid = [q for q, m, o in ends if m == l and o is not t and id(o) in LONE and q in LONE[id(o)] and min(math.dist(q, a), math.dist(q, c)) > .006 and t.HitTest(pcbnew.VECTOR2I(int(q[0] * 1e6), int(q[1] * 1e6)), 0)]
                if mid: E += [(a, mid[0], l, t, [a, mid[0]]), (mid[0], c, l, t, [mid[0], c])]; continue
                E.append((a, c, l, t, [a, tang(t), c] if ang < 100 else arcpts(t))); continue
            L = math.dist(a, c)
            if L < .0005: used.add(id(t)); continue
            cut = []
            for q, m, o in ends + [(k[0], None, None) for k in nodes if k[1] >> l & 1 and k[2] in ('via', 'pad', 'fix')]:
                if o is t or (m is not None and (m != l or o.Type() == AT and o in fil)): continue
                s = ((q[0] - a[0]) * (c[0] - a[0]) + (q[1] - a[1]) * (c[1] - a[1])) / L / L; h = abs((q[0] - a[0]) * (c[1] - a[1]) - (q[1] - a[1]) * (c[0] - a[0])) / L
                if (h < .012 or h < .055 and id(o) in LONE and any(math.dist(q, z) < 1e-6 for z in LONE[id(o)])) and .006 < s * L < L - .006: cut.append((s, q))
            z = [a] + [q for s, q in sorted(cut)] + [c]
            for q, r in zip(z, z[1:]):
                if math.dist(q, r) > .0005: E.append((q, r, l, t, [q, r]))
        adj = collections.defaultdict(list); ED = []; TINY = collections.defaultdict(list)
        for q, r, l, t, pts in E:
            i, j = node(q, l, 0), node(r, l, 0)
            if i == j:
                if nodes[i][2] in ('via', 'pt'): TINY[i].append(t)
                continue
            ED.append((i, j, l, t, pts)); adj[i].append(len(ED) - 1); adj[j].append(len(ED) - 1)
        stop = {i for i in range(len(nodes)) if nodes[i][2] in ('pad', 'fix') or len(adj[i]) != 2}; seen = set()
        for s in stop:
            for e0 in adj[s]:
                if e0 in seen: continue
                cur, e, path, tk, vv, wayp = s, e0, [], [], [], []
                while True:
                    seen.add(e); i, j, l, t, pts = ED[e]; f = i == cur; q = pts if f else pts[::-1]; nx = j if f else i; q = [nodes[cur][0]] + list(q[1:-1]) + [nodes[nx][0]]
                    path += [(l, *z) for z in q]; tk.append(t); cur = nx
                    if cur in stop: break
                    wayp.append(cur)
                    if nodes[cur][2] == 'via': vv.append(nodes[cur][3])
                    e = next(k for k in adj[cur] if k != e)
                A, B = nodes[s], nodes[cur]; w = min(t.GetWidth() for t in tk) / 1e6
                if s == cur or min(z[2] for z in path) > BOX[3] and n.split('/')[-1] not in ALSO: skipped['outside or loop'] += 1; continue
                if n.split('/')[-1] in FIX and any(z[0] == 2 for z in path): skipped['laid by hand on In4'] += 1; continue
                if max(t.GetWidth() for t in tk) - min(t.GetWidth() for t in tk) > 30000: skipped['widths'] += 1; continue
                tk += [t for v in wayp for t in TINY[v] if t not in tk]; ids = [t.m_Uuid.AsString() for t in tk + vv]; mid = sum(1 for t in tk if sum(1 for q in E if q[3] is t) > 1)
                for t in tk: used.add(id(t))
                for v in vv: used.add(id(v))
                ff = [t.m_Uuid.AsString() for t in fil if any(math.dist(P(t.GetMid()), z[0]) < 1.2 and z[2] != 'pad' for z in (A, B))]
                UN.append((nid(n), w, kind(n), A[0], A[1], B[0], B[1], path, [1 if v.GetViaType() == pcbnew.VIATYPE_THROUGH else 2 for v in vv], [round(v.GetWidth(v.TopLayer()) / 1e6, 3) for v in vv], [P(v.GetPosition()) for v in vv])); IDS.append(dict(net=n, w=w, ids=ids, fillets=ff, cut=mid))
    for t in ts:
        if id(t) in used: continue
        if t.Type() == VT:
            obst(t, mask(t), n, ('c', *P(t.GetPosition()), *P(t.GetPosition()), t.GetWidth(t.TopLayer()) / 2e6), via=1 if t.GetViaType() == pcbnew.VIATYPE_THROUGH else 2)
        elif t.GetLayer() in IX:
            pts = arcpts(t) if t.Type() == AT else [P(t.GetStart()), P(t.GetEnd())]
            for q, r in zip(pts, pts[1:]): obst(t, 1 << IX[t.GetLayer()], n, ('c', *q, *r, t.GetWidth() / 2e6))
with open(OUT, 'w') as f:
    print('U201', *bx(U201), file=f); q = b.GetBoardEdgesBoundingBox(); print('EDGE', *bx(q), file=f); [print('ADC', z.Outline(0).PointCount(), *(round(c, 4) for i in range(z.Outline(0).PointCount()) for c in P(z.Outline(0).CPoint(i))), file=f) for z in ADP]; [print('C', 31, -1, 2, 0, 0, 0, 0, *(round(c, 4) for c in (*q, *r)), .05, file=f) for q, r in EDGE]
    for g, *r in O:
        if g[0] == 'z': print('Z', *r, len(g[1]), *(round(c, 4) for p in g[1] for c in p), file=f)
        else: print({'r': 'R', 'c': 'C'}[g[0]], *r, *(round(c, 4) for c in g[1:]), file=f)
    for (n, w, k, a, am, c, cm, path, vk, vw, vp) in UN:
        print('N', n, w, k, *a, am, *c, cm, len(path), *(round(z, 4) if i % 3 else int(z) for q in path for i, z in enumerate(q)), len(vk), *(z for q in zip(vk, vw, (p[0] for p in vp), (p[1] for p in vp)) for z in q), file=f)
json.dump(dict(units=IDS, nets={v: k for k, v in NETS.items()}), open(OUT + '.json', 'w'))
print('obstacles', len(O), 'units', len(UN), dict(skipped))
