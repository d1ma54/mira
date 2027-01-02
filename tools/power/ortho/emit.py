#!/usr/bin/env python3
"""emit.py DIR RESULT.txt OUT.kicad_pcb : puts the courses of lay.cpp on the bare board: ends at the pad centres, arcs in the corners, rounded T-joints,
ground vias in a regular pattern, zones filled (31.12.2026)."""
import sys, os, json, math, collections, pcbnew
D, R, OUT = sys.argv[1:4]; b = pcbnew.LoadBoard(D + '/bare.kicad_pcb'); J = json.load(open(D + '/task.json')); U = J['units']; mm = pcbnew.ToMM; FM = pcbnew.FromMM
V = lambda q: pcbnew.VECTOR2I(FM(q[0]), FM(q[1])); P = lambda v: (mm(v.x), mm(v.y)); L = [b.GetLayerID(n) for n in ('F.Cu', 'B.Cu', 'In2.Cu')]; W = .2; PAD = {}
for p in b.GetPads(): PAD.setdefault(p.GetParentFootprint().GetReference() + '.' + p.GetNumber(), p)
res = collections.defaultdict(lambda: {'path': [], 'via': []}); cur = None
NOVIA = ('S:U401.9',)                                                    # ends in the pad of its own capacitor, the via of the capacitor serves both
NUM = collections.defaultdict(list); [NUM[u['name'].replace(' ', '_')].append(i) for i, u in enumerate(U)]
for l in open(R):
    f = l.split()
    if f[0] == 'net':
        NO = NUM.get(f[2]); NO = NO.pop(0) if NO else None                       # by name: the numbers change when the task is made anew
        if NO is None: print('not in the task', f[2]); cur = {'path': [], 'via': []}
        else: cur = res[NO]
        cur['ok'] = f[3] == '1'; cur['clash'] = int(f[4].split('/')[0])
    elif f[0] == 'path': v = f[2:]; cur['path'].append([(int(v[i]), float(v[i + 1]), float(v[i + 2])) for i in range(0, len(v), 3)])
    else: cur['via'].append((float(f[1]), float(f[2])))
bad = [U[i]['name'] for i, r in res.items() if not r['ok'] or r['clash']]; print('not laid or in conflict:', bad)
# exact pad centres: the run that starts at a pad moves sideways onto its centre line (0.04 mm at most)
def snap(u, r):
    C = [(PAD[q].GetPosition() if isinstance(q, str) else None, q) for q in u['pins']]; C = [((P(c)[0], 85.45) if c and q.startswith('J101.') else P(c) if c else tuple(q[:2]), min(mm(PAD[q].GetSizeX()), mm(PAD[q].GetSizeY())) if c else 9) for c, q in C]
    Q = [[list(a) for a in p] for p in r['path']]; held = set()                 # the whole straight line moves, with its vias and with every branch that ends on it
    def chain(pi, i, k):                                                     # points of the net on the same straight line through this point
        o = 3 - k; c = Q[pi][i][k]; seen = {(pi, i)}; todo = [(pi, i)]
        while todo:
            a, n = todo.pop(); q = Q[a][n]
            for m in (n - 1, n + 1):
                if not (0 <= m < len(Q[a]) and abs(Q[a][m][k] - c) < 1e-6): continue
                z = Q[a][m]; lo, hi = sorted((q[o], z[o]))
                if (a, m) not in seen: seen.add((a, m)); todo.append((a, m))
                for d, w in enumerate(Q):
                    for g, v in enumerate(w):
                        if (d, g) not in seen and abs(v[k] - c) < 1e-6 and lo - 1e-6 <= v[o] <= hi + 1e-6 and (v[0] in (q[0], z[0])): seen.add((d, g)); todo.append((d, g))
            for d, w in enumerate(Q):
                for g, v in enumerate(w):
                    if (d, g) not in seen and v[0] == q[0] and abs(v[1] - q[1]) + abs(v[2] - q[2]) < 1e-6: seen.add((d, g)); todo.append((d, g))
        return seen
    for pi, p in enumerate(Q):
        for e in (0, len(p) - 1):
            if len(p) < 2: continue
            for c, s in sorted(C, key=lambda c: c[1]):
                if abs(c[0] - p[e][1]) >= .04 or abs(c[1] - p[e][2]) >= .04: continue
                for k in (1, 2):
                    S = {(a, n, k) for a, n in chain(pi, e, k)}
                    if S & held: continue
                    for a, n, _ in S: Q[a][n][k] = c[k - 1]
                    held |= S
                break
    r['path'] = [[tuple(a) for a in p] for p in Q]
    # vias sit where the layers change
    via = set()
    for p in r['path']:
        for i in range(len(p) - 1):
            if p[i][0] != p[i + 1][0]:
                q = p[i]; o = p[i + 1]
                if math.dist(q[1:], o[1:]) > 1e-6:      # one side was moved: take it over on the other layer
                    k = 1 if abs(q[1] - o[1]) > 1e-6 else 2; new = q; j = i + 1; old = o[k]
                    while j < len(p) and abs(p[j][k] - old) < 1e-6 and p[j][0] == o[0]: t = list(p[j]); t[k] = new[k]; p[j] = tuple(t); j += 1
                via.add((round(p[i][1], 4), round(p[i][2], 4)))
    if u['kind'] == 1 and u['name'] not in NOVIA: via = {(round(p[-1][1], 4), round(p[-1][2], 4)) for p in r['path']}
    r['via'] = sorted(via)
KEEP = []; G = collections.defaultdict(set); IT = {}
def cells(bb): return [(i, j) for i in range(int(bb[0] // 1), int(bb[2] // 1) + 1) for j in range(int(bb[1] // 1), int(bb[3] // 1) + 1)]
def reg(o):
    KEEP.append(o)
    q = o.GetBoundingBox(); bb = tuple(mm(z) for z in (q.GetLeft(), q.GetTop(), q.GetRight(), q.GetBottom()))
    for l in L:
        if o.IsOnLayer(l):
            k = (id(o), l); IT[k] = (o, o.GetEffectiveShape(l), o.GetNetname(), o.Type())
            for c in cells(bb): G[c].add(k)
FINE = [z for z in b.Zones() if z.GetIsRuleArea()]
def free(net, l, pts, w=W, cl=.25):
    s = pcbnew.SHAPE_LINE_CHAIN(); [s.Append(V(p)) for p in pts]; bb = (min(p[0] for p in pts) - .5, min(p[1] for p in pts) - .5, max(p[0] for p in pts) + .5, max(p[1] for p in pts) + .5)
    for k in {k for c in cells(bb) for k in G[c]}:
        o, sh, n, ty = IT[k]
        if k[1] != l or n == net: continue
        if sh.Collide(s, FM(cl + w / 2) - 2000): return False
    return True
for o in list(b.GetTracks()) + list(b.GetPads()): reg(o)
cnt = collections.Counter()
def track(net, l, a, c, m=None):
    if math.dist(a, c) < 1e-3: return
    o = pcbnew.PCB_ARC(b) if m else pcbnew.PCB_TRACK(b); o.SetStart(V(a)); o.SetEnd(V(c)); m and o.SetMid(V(m)); o.SetWidth(FM(W)); o.SetLayer(L[l]); o.SetNet(b.FindNet(net)); b.Add(o); KEEP.append(o); reg(o); return o
def via(net, q):
    if any(t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == net and math.dist(P(t.GetPosition()), q) < .26 for t in b.GetTracks()): return
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(q)); v.SetDrill(300000); v.SetWidth(600000); v.SetNet(b.FindNet(net)); b.Add(v); KEEP.append(v); reg(v); cnt['via'] += 1
runs = []
for i, u in enumerate(U):
    if i not in res or not res[i]['path']: continue
    snap(u, res[i]); net = u.get('real') or u['net']; at = [q for p in res[i]['path'] for q in (p[0], p[-1])]
    for q in res[i]['via']: via(net, q)
    for p in res[i]['path']:
        run = [p[0]]
        for a, c in zip(p, p[1:]):
            if a[0] != c[0]: runs.append((net, run, i)); run = [c]
            else: run.append(c)
        runs.append((net, run, i))
    for q in u['pins']:
        if isinstance(q, str) and q.startswith('J101.'):
            c = P(PAD[q].GetPosition()); l = 0 if PAD[q].IsOnLayer(L[0]) else 1; hit = [z for z in runs if z[2] == i and z[1][0][0] == l and any(math.dist(e[1:], (c[0], 85.45)) < .05 for e in (z[1][0], z[1][-1]))]
            for z in hit[:1]:
                e = 0 if math.dist(z[1][0][1:], (c[0], 85.45)) < .05 else -1; k = 1 if e == 0 else -2; z[1][e] = (l, c[0], 87.0)
                if abs(z[1][k][2] - 85.45) < .05: z[1].insert(1 if e == 0 else len(z[1]) - 1, (l, c[0], z[1][k][2]))
    if u.get('tail'):
        x, y, r = u['tail'][:3]; c = P(PAD[r].GetPosition()) if len(u['tail']) < 4 else tuple(u['tail'][3]); tl = 0 if PAD[r].IsOnLayer(L[0]) else 1; runs.append((net, [(tl, x, y), (tl, *((c[0], y) if abs(c[0] - x) > abs(c[1] - y) and abs(c[1] - y) > .05 else c))], i))
runs = [(n, [q for k, q in enumerate(r) if k == 0 or math.dist(q[1:], r[k - 1][1:]) > 1e-4], i) for n, r, i in runs]; runs = [r for r in runs if len(r[1]) > 1]
# all copper of a net on one layer as one web of lines: lines almost on top of each other become one, then corners and joints are rounded node by node
WEB = collections.defaultdict(lambda: [[], [], []])               # (net, layer): lying (y, x0, x1), standing (x, y0, y1), slanting (a, c)
for net, r, i in runs:
    for a, c in zip(r, r[1:]):
        (x, y), (u, v) = a[1:], c[1:]; w = WEB[net, r[0][0]]
        if abs(y - v) < 1e-3: w[0].append([y, min(x, u), max(x, u)])
        elif abs(x - u) < 1e-3: w[1].append([x, min(y, v), max(y, v)])
        else: w[2].append((a[1:], c[1:]))
FIX = collections.defaultdict(list)
for o in list(b.GetTracks()) + list(b.GetPads()):
    if o.Type() in (pcbnew.PCB_VIA_T, pcbnew.PCB_PAD_T): FIX[o.GetNetname()].append((P(o.GetPosition()), o))
def union(S):
    out = []
    for c, a, e in sorted(S, key=lambda q: (round(q[0], 3), q[1])):
        if out and abs(out[-1][0] - c) < .0015 and a <= out[-1][2] + .002: out[-1][2] = max(out[-1][2], e)
        else: out.append([c, a, e])
    return out
def tidy(net, l, w):
    for turn in range(12):
        w[0], w[1] = union(w[0]), union(w[1]); hit = False
        for d in (0, 1):                                                     # an end that falls a little short of a line across, or beyond it, lands on it
            for A in w[d]:
                for C in w[1 - d]:
                    if A[1] - .05 <= C[0] <= A[2] + .05:
                        for e in (1, 2):
                            if 0 < abs(C[e] - A[0]) < .045 and not (C[1] < A[0] - .05 and C[2] > A[0] + .05): C[e] = A[0]
        for d in (0, 1):
            fx = [(p[1 - d], p[d]) for p, o in FIX[net] if o.IsOnLayer(L[l])]; hold = lambda s: any(abs(c - s[0]) < .004 and s[1] - .01 < t < s[2] + .01 for c, t in fx)
            for A in w[d]:
                for B in w[d]:
                    if A is B or not .0015 <= abs(A[0] - B[0]) <= .32 or min(A[2], B[2]) - max(A[1], B[1]) < -.05 or hold(B): continue
                    q = [(A[0], B[1]), (A[0], B[2])]; q = [(y, x) for x, y in q] if d == 0 else q
                    if not free(net, L[l], q, cl=.222): continue
                    if any(not free(net, L[l], [(A[0], C[0]), (B[0], C[0])] if d else [(C[0], A[0]), (C[0], B[0])], cl=.222) for C in w[1 - d] if B[1] - .003 <= C[0] <= B[2] + .003 and min(abs(C[1] - B[0]), abs(C[2] - B[0])) < .003): continue
                    for C in w[1 - d]:                                       # the lines across follow
                        if B[1] - .003 <= C[0] <= B[2] + .003:
                            for e in (1, 2):
                                if abs(C[e] - B[0]) < .003: C[e] = A[0]
                        if C[1] > C[2]: C[1], C[2] = C[2], C[1]
                    B[0] = A[0]; hit = True; cnt['merged'] += 1; break
                if hit: break
            if hit: break
        if not hit: break
    w[0] = [s for s in w[0] if s[2] - s[1] > .002]; w[1] = [s for s in w[1] if s[2] - s[1] > .002]
def web(net, l, w):                                                          # nodes -> {direction: neighbour}
    N = collections.defaultdict(dict); H, S = w[0], w[1]; key = lambda x, y: (round(x, 3), round(y, 3)); own = [p for p, o in FIX[net] if o.IsOnLayer(L[l])]
    for d in (0, 1):
        for c, a, e in w[d]:
            at = {a, e} | {o[0] for o in w[1 - d] if o[1] - .003 <= c <= o[2] + .003 and a < o[0] < e} | {p[d] for p in own if abs(p[1 - d] - c) < .02 and a < p[d] < e}
            for A, C in w[2]:
                for p in (A, C):
                    if abs(p[1 - d] - c) < .003 and a < p[d] < e: at.add(p[d])
            z = sorted(at); z = [t for k, t in enumerate(z) if k == 0 or t - z[k - 1] > .0015]
            for p, q in zip(z, z[1:]):
                A, C = (key(p, c), key(q, c)) if d == 0 else (key(c, p), key(c, q)); N[A][(1, 0) if d == 0 else (0, 1)] = C; N[C][(-1, 0) if d == 0 else (0, -1)] = A
    return N
plain = {}; short = []; OLD = [t for t in b.GetTracks() if t.Type() != pcbnew.PCB_VIA_T]
lay = lambda net, l, w: [track(net, l, *(((s[1], s[0]), (s[2], s[0])) if d == 0 else ((s[0], s[1]), (s[0], s[2])))) for d in (0, 1) for s in w[d]] + [track(net, l, a, c) for a, c in w[2]]
for (net, l), w in WEB.items(): plain[net, l] = lay(net, l, w)
def drop(o):
    for l in L: IT.pop((id(o), l), None)
    for c in cells(tuple(mm(z) for z in (o.GetBoundingBox().GetLeft(), o.GetBoundingBox().GetTop(), o.GetBoundingBox().GetRight(), o.GetBoundingBox().GetBottom()))):
        for l in L: G[c].discard((id(o), l))
    b.Remove(o)
for (net, l), w in WEB.items():
    for o in plain[net, l]: o and drop(o)
    tidy(net, l, w); plain[net, l] = [track(net, l, *(((s[1], s[0]), (s[2], s[0])) if d == 0 else ((s[0], s[1]), (s[0], s[2])))) for d in (0, 1) for s in w[d]] + [track(net, l, a, c) for a, c in w[2]]
RR = (.8, .7, .6, .5, .4, .3, .25, .2, .15, .1)
for (net, l), w in WEB.items():
    for o in plain[net, l]: o and drop(o)
    N = web(net, l, w); slant = [p for a, c in w[2] for p in (a, c)]
    inpad = lambda q: next((o for p, o in FIX[net] if o.IsOnLayer(L[l]) and o.HitTest(V(q))), None)
    held = lambda q: inpad(q) or any(math.dist(q, p) < .01 for p in slant) or any(t.GetNetname() == net and t.GetLayer() == L[l] and t.HitTest(V(q)) for t in OLD)
    while True:                                                              # stubs left by the merging
        z = [q for q in N if len(N[q]) == 1 and not held(q) and math.dist(q, next(iter(N[q].values()))) < .5]
        if not z: break
        for q in z:
            for u, o in list(N[q].items()): N[o].pop((-u[0], -u[1]), None); cnt['stubs'] += 1
            del N[q]
    # rings: pads are one node, runs between joints are the links; what closes a ring goes, the longest first
    ip = {q: inpad(q) for q in N}; cl = {q: id(ip[q]) if ip[q] else q for q in N}; end = lambda q: len(N[q]) != 2 or bool(ip[q]) or bool(held(q)); runs2 = []; seen = set(); hurt = set()
    pid = {}
    for q in N:
        if ip[q]: pid.setdefault((P(ip[q].GetPosition()), ip[q].GetClass()), q)
    cl = {q: ('pad', P(ip[q].GetPosition())) if ip[q] else q for q in N}
    for q in list(N):
        if not end(q): continue
        for u in N[q]:
            if (q, u) in seen: continue
            c = [q]; o, d = q, u; s = 0
            while True:
                n = N[o][d]; s += math.dist(o, n); seen.add((o, d)); seen.add((n, (-d[0], -d[1]))); c.append(n); o = n
                if end(o): break
                d = next(k for k in N[o] if k != (-d[0], -d[1]))
            runs2.append((s + .4 * len(c), c))
    up = {}
    def root(z):
        while up.get(z, z) != z: z = up[z]
        return z
    for s, c in sorted(runs2, key=lambda z: z[0]):
        a, e = root(cl[c[0]]), root(cl[c[-1]])
        if cl[c[0]] == cl[c[-1]] and len(c) == 2: continue                   # inside one pad
        if a != e: up[a] = e; continue
        cnt['rings'] += 1; print('ring opened', net, 'FBI'[l], c[0], c[-1], round(s, 1))
        hurt |= set(c)
        for x, y in zip(c, c[1:]):
            for u in [u for u in N[x] if N[x][u] == y]: del N[x][u]
            for u in [u for u in N[y] if N[y][u] == x]: del N[y][u]
    for q in [q for q in N if not N[q]]: del N[q]
    while True:
        z = [q for q in N if q in hurt and len(N[q]) == 1 and not held(q)]
        if not z: break
        for q in z:
            for u, o in list(N[q].items()): N[o].pop((-u[0], -u[1]), None); hurt.add(o)
            del N[q]
    def straight(q, u):                                                      # how far a straight line goes from q, up to a pad, a via or a corner
        s = 0; o = q
        while u in N[o]:
            n = N[o][u]; s += math.dist(o, n); o = n
            if inpad(o): return s, inpad(o)
            if len(N[o]) > 2 or u not in N[o]: return s, 'node'
        return s, 'node'
    def leave(p, c, u, s, joint):                                                   # the arc starts .1 mm outside the pad if there is any room for that
        k = 0
        while k < 4 and p.HitTest(V((c[0] - u[0] * k, c[1] - u[1] * k))): k += .02
        if joint: return s - k + .05                                         # a joint may melt into the pad
        g = s - k - .1
        if g < .1: short.append((net, b.GetLayerName(L[l]), tuple(round(z, 2) for z in c), round(s - k, 2), p.GetClass()[4:])); g = max(s - k, .1)
        return g
    o_end = lambda q, u, s: (q[0] + u[0] * s, q[1] + u[1] * s)
    LEG = {}; cut = collections.defaultdict(set)
    for q in list(N):
        D = list(N[q]); pd = inpad(q)
        if held(q) and not pd or pd and (pd.Type() == pcbnew.PCB_VIA_T or math.dist(P(pd.GetPosition()), q) < .06): continue
        pairs = [(u, v) for k, u in enumerate(D) for v in D[k + 1:] if u[0] * v[0] + u[1] * v[1] == 0]
        if not pairs or len(D) == 2 and pd: continue
        room = {}
        for u in D: s, how = straight(q, u); room[u] = s / 2 if how == 'node' else leave(how, o_end(q, u, s), u, s, len(D) > 2)
        good = lambda R0, u, v: R0 <= min(room[u], room[v]) + 1e-6 and free(net, L[l], [(q[0] + u[0] * R0, q[1] + u[1] * R0), (q[0] + (u[0] + v[0]) * R0 * (1 - math.sqrt(.5)), q[1] + (u[1] + v[1]) * R0 * (1 - math.sqrt(.5))), (q[0] + v[0] * R0, q[1] + v[1] * R0)])
        size = RR if len(D) == 2 else (.5, .4, .3, .25, .2, .15, .1); LEG[q] = {}
        for R0 in size:                                                      # equal arcs on both sides of a branch; if they would be tiny, each as large as it can be
            if all(good(R0, *p) for p in pairs): LEG[q] = {p: R0 for p in pairs}; break
        if len(D) > 2 and (not LEG[q] or R0 < .3): LEG[q] = {p: next(R0 for R0 in size if good(R0, *p)) for p in pairs if any(good(R0, *p) for R0 in size)}
        cnt[('R%.2f' if len(D) == 2 else 'T%.2f') % min(LEG[q].values(), default=0)] += 1
    done = set()
    for q in list(N):                                                        # straight pieces, cut where an arc lands
        for u, o in N[q].items():
            if (o, q) in done: continue
            done.add((q, o)); s = math.dist(q, o); at = [0, s]
            for (n, sg, base) in ((q, 1, 0), (o, -1, s)):
                uu = (u[0] * sg, u[1] * sg); cuts = {R0 for p, R0 in LEG.get(n, {}).items() if uu in p}; at += [base + sg * R0 for R0 in cuts]
                if cuts and len(N[n]) == 2: at.remove(base)
            at = sorted(at)
            for x, y in zip(at, at[1:]): track(net, l, (q[0] + u[0] * x, q[1] + u[1] * x), (q[0] + u[0] * y, q[1] + u[1] * y))
    for q, own in LEG.items():
        for (u, v), R0 in own.items(): f = R0 * (1 - math.sqrt(.5)); track(net, l, (q[0] + u[0] * R0, q[1] + u[1] * R0), (q[0] + v[0] * R0, q[1] + v[1] * R0), (q[0] + (u[0] + v[0]) * f, q[1] + (u[1] + v[1]) * f))
    for a, c in w[2]: track(net, l, a, c)
print('turns right at a pad', len(short), *short, sep='\n   ')
# ground vias: a 5 mm pattern where both sides have room
n0 = cnt['via']; ed = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(ed, True); ZN = [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() != 'GND' and (z.IsOnLayer(L[0]) or z.IsOnLayer(L[1]))]; GV = [P(t.GetPosition()) for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == 'GND']
_o = ed.Outline(0); _q = [P(_o.CPoint(i)) for i in range(_o.PointCount())]; EDGE = list(zip(_q, _q[1:] + _q[:1]))
def sg(p, a, c):
    dx, dy = c[0] - a[0], c[1] - a[1]; L = dx * dx + dy * dy; t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L)) if L else 0; return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)
def room(q):
    s = pcbnew.SHAPE_CIRCLE(V(q), FM(.3))
    for c in cells((q[0] - .7, q[1] - .7, q[0] + .7, q[1] + .7)):
        for k in G[c]:
            o, sh, n, ty = IT[k]
            if sh.Collide(s, FM(.15 if ty == pcbnew.PCB_PAD_T and n == 'GND' else .3)): return False
    return not any(z.Outline().Collide(V(q), FM(.6)) for z in ZN) and ed.Outline(0).PointInside(V(q)) and all(sg(q, a, c) > 1.0 for a, c in EDGE)
y = 52.5
while y < 84:
    x = 22.5
    while x < 153:
        c = min(((math.hypot(dx, dy), x + dx, y + dy) for dx in (0, .5, -.5, 1, -1) for dy in (0, .5, -.5, 1, -1)), key=lambda c: c[0] if room(c[1:]) else 99)
        if room(c[1:]) and all(math.dist(c[1:], g) > 2.4 for g in GV): via('GND', c[1:]); GV.append(c[1:])
        x += 5
    y += 5
print('ground vias added', cnt['via'] - n0); pcbnew.ZONE_FILLER(b).Fill(b.Zones())
# ground contacts of the slot whose pour is cut off from every via get their own one, in the row of the other contact vias
def lost():
    out = []
    for l in L[:2]:
        for z in b.Zones():
            if z.GetNetname() != 'GND' or not z.IsOnLayer(l) or z.GetIsRuleArea(): continue
            fp = z.GetFilledPolysList(l)
            for i in range(fp.OutlineCount()):
                o = pcbnew.SHAPE_POLY_SET(fp.Outline(i)); xs = [mm(p.GetPosition().x) for n, p in PAD.items() if n.startswith('J101.') and p.GetNetname() == 'GND' and p.IsOnLayer(l) and o.Collide(V((mm(p.GetPosition().x), 84.9)), FM(.1))]
                if xs and not any(t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == 'GND' and o.Collide(t.GetPosition(), FM(.31)) for t in b.GetTracks()): out.append(xs)
    return out
for xs in lost():
    c = [(x, y) for x in sorted(xs, key=lambda x: abs(x - sum(xs) / len(xs))) for y in (84.85, 84.6, 84.35, 84.1) if room((x, y))]
    if c: via('GND', c[0]); cnt['slot gnd'] += 1
    else: print('slot ground without a via', xs)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(OUT); print(dict(cnt))
