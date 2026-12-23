#!/usr/bin/env python3
"""slot_pairs.py IN OUT : the six LVDS pairs of the slot (In4). 1) TRIG_N leaves its ball straight up instead of the 10 mm loop.
2) The shorter half of every pair gets a run of round waves (four quarter arcs each) on its outer side, on the first clear
straight piece counted from the FPGA. Length = path from ball to connector pad over the net graph, so stubs do not count."""
import sys, math, heapq, collections, pcbnew, numpy as np
sys.path.insert(0, __file__.rsplit('/', 2)[0]); from pairlib import arc_points
mm, FM = pcbnew.ToMM, pcbnew.FromMM; b = pcbnew.LoadBoard(sys.argv[1]); KEEP = []; I4, F_ = pcbnew.In4_Cu, pcbnew.F_Cu
NAMES = {str(n).split('/')[-1]: str(n) for n in b.GetNetsByName().keys()}; full = NAMES.__getitem__
P = lambda v: (mm(v.x), mm(v.y)); V = lambda q: pcbnew.VECTOR2I(FM(q[0]), FM(q[1]))
def rm(t): b.Remove(t); KEEP.append(t)
def seg(net, l, w, *pts):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(a)); t.SetEnd(V(c)); t.SetWidth(FM(w)); t.SetLayer(l); t.SetNet(b.FindNet(net)); b.Add(t)
def arc(net, l, w, a, m, c):
    t = pcbnew.PCB_ARC(b); t.SetStart(V(a)); t.SetMid(V(m)); t.SetEnd(V(c)); t.SetWidth(FM(w)); t.SetLayer(l); t.SetNet(b.FindNet(net)); b.Add(t)
near = lambda a, c, e=.02: math.dist(a, c) < e
# ---- 0. exact duplicates of tracks above the channels
seen = set()
for t in list(b.GetTracks()):
    if t.Type() != pcbnew.PCB_TRACE_T or max(t.GetStart().y, t.GetEnd().y) > FM(44.72): continue
    q = (t.GetNetCode(), t.GetLayer(), t.GetWidth(), *sorted([(t.GetStart().x, t.GetStart().y), (t.GetEnd().x, t.GetEnd().y)]))
    if q in seen: rm(t)
    seen.add(q)
print('duplicate tracks removed', len(KEEP))
# ---- 1. TRIG_N
N = full('TRIG_N')
if any(near(P(t.GetPosition()), (80.225, 31.8)) for t in b.GetTracks() if t.GetNetname() == N and t.Type() == pcbnew.PCB_VIA_T):
    for t in list(b.GetTracks()):
        if t.GetNetname() == N and max(mm(t.GetStart().x), mm(t.GetEnd().x)) < 85.6 and mm(t.GetStart().y) < 33: rm(t)
        elif t.GetNetname() == 'Net-(J201-TDI)' and t.GetLayer() == I4 and t.Type() != pcbnew.PCB_VIA_T and near(P(t.GetStart()), (84.175, 31.25)): rm(t)
        elif t.GetNetname() == full('TRIG_P') and t.Type() == pcbnew.PCB_VIA_T and near(P(t.GetPosition()), (83.225, 30.4)): t.SetWidth(F_, FM(.4))
    seg('Net-(J201-TDI)', I4, .09, (84.175, 31.25), (84.04, 31.385), (82.935, 31.385), (82.8, 31.25), (77.325, 31.25))
    seg(N, F_, .09, (83.225, 31.8), (83.225, 30.97)); v = pcbnew.PCB_VIA(b); v.SetPosition(V((83.225, 30.97))); v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetWidth(F_, FM(.4)); v.SetDrill(FM(.3)); v.SetLayerPair(F_, pcbnew.B_Cu); v.SetNet(b.FindNet(N)); b.Add(v)
    seg(N, I4, .09, (83.225, 30.97), (83.345, 30.85), (84.237, 30.85), (85.082, 30.005))
# ---- 1b. TX1_N ran 4 mm north on In4 and back over itself: straight from its via into the pair
N = full('TX1_N'); hp = [t for t in b.GetTracks() if t.GetNetname() == N and t.GetLayer() == I4 and t.Type() == pcbnew.PCB_TRACE_T and min(mm(t.GetStart().x), mm(t.GetEnd().x)) > 89.42 and max(mm(t.GetStart().y), mm(t.GetEnd().y)) < 40.25]
if len(hp) >= 4:
    for t in hp: rm(t)
    for t in b.GetTracks():
        if t.GetNetname() == N and t.GetLayer() == I4 and t.Type() == pcbnew.PCB_TRACE_T:
            for g, e in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
                if near(P(g()), (89.43, 40.093)): e(V((89.323, 40.2)))
    seg(N, I4, .09, (90.775, 40.2), (89.323, 40.2))
# ---- lengths over the graph
def path(name):
    net = full(name); T = [t for t in b.GetTracks() if t.GetNetname() == net]; G = collections.defaultdict(list); pts = collections.defaultdict(set)
    seg_ = [t for t in T if t.Type() != pcbnew.PCB_VIA_T]; k = lambda l, q: (l, round(q[0], 3), round(q[1], 3)); ln = lambda a, c, d: (G[a].append((c, d)), G[c].append((a, d)))
    for t in seg_:
        for q in (P(t.GetStart()), P(t.GetEnd())): pts[t.GetLayer()].add(q)
    for l in pts:                                    # ends that meet within half a track width are one node
        q = sorted(pts[l])
        for i, x in enumerate(q):
            for y in q[i + 1:]:
                if y[0] - x[0] > .045: break
                if math.dist(x, y) < .045: ln(k(l, x), k(l, y), math.dist(x, y))
    for v in T:
        if v.Type() == pcbnew.PCB_VIA_T:
            for l in pts:
                if v.IsOnLayer(l):
                    for q in pts[l]:
                        d = math.dist(q, P(v.GetPosition()))
                        if d < .2: ln(('v', v.m_Uuid.AsString()), k(l, q), d)
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetname() == net:
                for l in pts:
                    if p.IsOnLayer(l):
                        for q in pts[l]:
                            if p.HitTest(V(q), FM(.03)): ln(('p', f.GetReference()), k(l, q), 0)
                for v in T:
                    if v.Type() == pcbnew.PCB_VIA_T and p.HitTest(v.GetPosition()): ln(('p', f.GetReference()), ('v', v.m_Uuid.AsString()), 0)
    for t in seg_:
        a, e = P(t.GetStart()), P(t.GetEnd()); L = math.dist(a, e); on = [(0, a), (mm(t.GetLength()), e)]
        if t.Type() == pcbnew.PCB_TRACE_T and L > .01:
            for q in pts[t.GetLayer()]:
                s = ((q[0] - a[0]) * (e[0] - a[0]) + (q[1] - a[1]) * (e[1] - a[1])) / L
                if 0 < s < L and abs((q[0] - a[0]) * (e[1] - a[1]) - (q[1] - a[1]) * (e[0] - a[0])) / L < .07: on.append((s, q))          # touching itself counts: current takes the short way
        on.sort()
        for (s, q), (s2, q2) in zip(on, on[1:]): ln(k(t.GetLayer(), q), k(t.GetLayer(), q2), s2 - s)
    D = {('p', 'U201'): 0}; h = [(0, 0, ('p', 'U201'))]; c = 0
    while h:
        d, _, n = heapq.heappop(h)
        if n == ('p', 'J101'): return d, D
        if d > D[n]: continue
        for m, w in G[n]:
            if d + w < D.get(m, 1e9): D[m] = d + w; c += 1; heapq.heappush(h, (d + w, c, m))
    return None, D
# ---- 2. waves
def shapes(net, mate):
    out = []
    for t in b.GetTracks():
        if t.GetNetname() in (net, mate): continue
        if t.Type() == pcbnew.PCB_VIA_T:
            if t.IsOnLayer(I4): q = P(t.GetPosition()); out.append((q, q, max(mm(t.GetWidth(F_)) / 2 + .2, mm(t.GetDrillValue()) / 2 + .2)))
        elif t.GetLayer() == I4: out.append((P(t.GetStart()), P(t.GetEnd()), mm(t.GetWidth()) / 2 + (.5 if t.GetNetClassName() == 'LowCurrent' else .2)))
    return out
def room(Q, ob):          # least spare room of points Q (n,2) to obstacles ob (m,5: x1 y1 x2 y2 need)
    if not len(ob): return 9
    d = ob[:, 2:4] - ob[:, :2]; n = np.maximum((d ** 2).sum(1), 1e-12); w = Q[:, None, :] - ob[None, :, :2]
    k = np.clip((w * d).sum(2) / n, 0, 1); return float((np.sqrt(((w - k[..., None] * d) ** 2).sum(2)) - ob[:, 4]).min())
def sd(p, a, c):
    n = (c[0] - a[0]) ** 2 + (c[1] - a[1]) ** 2; k = max(0, min(1, ((p[0] - a[0]) * (c[0] - a[0]) + (p[1] - a[1]) * (c[1] - a[1])) / n)) if n else 0
    return math.hypot(p[0] - a[0] - k * (c[0] - a[0]), p[1] - a[1] - k * (c[1] - a[1]))
for pair, part in [] if '--no-waves' in sys.argv else [(q, f) for q in ('TRIG', 'TX0', 'TX1', 'RX0', 'RX1', 'LINK_CLK') for f in (1, .7, .5, 1, .5, 1, .5, 1)]:      # all at once, else in shares over several straight pieces
    (lp, dp), (ln_, dn) = path(pair + '_P'), path(pair + '_N'); need = abs(lp - ln_)
    if need < .1: continue
    print(pair, 'P %.2f N %.2f diff %.2f' % (lp, ln_, lp - ln_), end=' ')
    need *= part
    s, D = (pair + '_P', dp) if lp < ln_ else (pair + '_N', dn); net = full(s); mate = full(pair + ('_N' if s[-1] == 'P' else '_P')); done = False
    ob = np.array([(*x, *y, w) for x, y, w in shapes(net, mate)]); mt = [(P(t.GetStart()), P(t.GetEnd())) for t in b.GetTracks() if t.GetNetname() == mate and t.Type() == pcbnew.PCB_TRACE_T and t.GetLayer() == I4]
    c = [t for t in b.GetTracks() if t.GetNetname() == net and t.Type() == pcbnew.PCB_TRACE_T and t.GetLayer() == I4 and mm(t.GetLength()) > 2.5]
    dist = lambda t: min(D.get((I4, round(q[0], 3), round(q[1], 3)), 999) for q in (P(t.GetStart()), P(t.GetEnd())))
    for t in sorted(c, key=dist):
        a, e = P(t.GetStart()), P(t.GetEnd())
        if D.get((I4, round(a[0], 3), round(a[1], 3)), 999) > D.get((I4, round(e[0], 3), round(e[1], 3)), 999): a, e = e, a
        L = math.dist(a, e); u = ((e[0] - a[0]) / L, (e[1] - a[1]) / L); m = ((a[0] + e[0]) / 2, (a[1] + e[1]) / 2)
        side = min(((-u[1], u[0]), (u[1], -u[0])), key=lambda n: -min(sd((m[0] + n[0] * .1, m[1] + n[1] * .1), *q) for q in mt))
        lo, hi = np.minimum(a, e) - 2, np.maximum(a, e) + 2
        on = ob[(np.minimum(ob[:, 0], ob[:, 2]) < hi[0]) & (np.maximum(ob[:, 0], ob[:, 2]) > lo[0]) & (np.minimum(ob[:, 1], ob[:, 3]) < hi[1]) & (np.maximum(ob[:, 1], ob[:, 3]) > lo[1])]
        for n in range(max(1, math.ceil(need / (2.2832 * .3))), 20):
            r = need / n / 2.2832; g = max(.25, .3 - 2 * r + .2); run = n * (4 * r + g)
            if r < .1 or run > L - .6: continue
            X = lambda s0, h: (a[0] + u[0] * s0 + side[0] * h, a[1] + u[1] * s0 + side[1] * h); k = r * math.sqrt(.5)
            for s0 in [.3 + .2 * i for i in range(int((L - .6 - run) / .2) + 1)]:
                box = [X(s0 + run * i / 60, h) for i in range(61) for h in (0, 2 * r)]
                if room(np.array(box), on) < .05: continue
                w = mm(t.GetWidth()); cur = s0; pts = [(a, X(s0, 0))]
                for i in range(n):
                    A = lambda s1, h1, s2, h2, s3, h3: arc(net, I4, w, X(s1, h1), X(s2, h2), X(s3, h3))
                    A(cur, 0, cur + k, r - k, cur + r, r); A(cur + r, r, cur + 2 * r - k, r + k, cur + 2 * r, 2 * r)
                    A(cur + 2 * r, 2 * r, cur + 2 * r + k, r + k, cur + 3 * r, r); A(cur + 3 * r, r, cur + 4 * r - k, r - k, cur + 4 * r, 0)
                    nxt = cur + 4 * r + g if i < n - 1 else L; pts.append((X(cur + 4 * r, 0), X(nxt, 0))); cur = nxt
                rm(t); [seg(net, I4, w, *q) for q in pts]; done = True; print('%s: %d waves r %.3f at %.1f mm from the FPGA, near (%.1f, %.1f)' % (s, n, r, dist(t) + s0, *X(s0, 0))); break
            if done: break
        if done: break
    if not done: print('no room for %.2f mm in one piece' % need)
print('after:', *['%s %+.3f' % (q, path(q + '_P')[0] - path(q + '_N')[0]) for q in ('TRIG', 'TX0', 'TX1', 'RX0', 'RX1', 'LINK_CLK')])
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(sys.argv[2])
