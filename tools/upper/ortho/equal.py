#!/usr/bin/env python3
"""equal.py IN OUT [-n] : makes the halves of every LVDS pair equally long (30.12.2026, asked by the project manager).
The shorter half gets ONE rectangular step to its outer side, near the end where the difference arises; no waves. Clearances are checked against the copper of the layer."""
import sys, os, math, collections, re; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'finish'))
import lay, pcbnew; from lay import *
b = load(sys.argv[1]); LIM = .16; Q = 2 - math.pi / 2
T = collections.defaultdict(list); [T[short(t.GetNetname())].append(t) for t in b.GetTracks()]
PR = sorted({(n, n[:-1] + 'N') for n in T if re.match(r'(LINK_CLK|TRIG|RX\d|TX\d|S[AB]_(CLK|DCO|FCO))_P$', n)} | {(n, n.replace('DP', 'DN')) for n in T if re.match(r'S[AB]_DP\d$', n)})
XT = {}                                          # sampling clocks count from the pin of the converter, through the coupling capacitor
for s_, u in (('SA', 'U401'), ('SB', 'U501')):
    for h_, k_, c_ in (('P', '+', 'C480'), ('N', '-', 'C481')):
        c_ = c_ if s_ == 'SA' else c_.replace('C4', 'C5'); pin = at(u + ('.10' if h_ == 'P' else '.9')); a, d = at(c_ + '.2'), at(c_ + '.1')
        XT[f'{s_}_CLK_{h_}'] = abs(pin[0] - a[0]) + abs(pin[1] - a[1]) + math.dist(a, d) - (.4292 * .15 if h_ == 'P' else 0)
ln = lambda n: XT.get(n, 0) + sum(t.GetLength() for t in T[n] if t.Type() != VT) / 1e6
CY = fp('U201').GetCourtyard(pcbnew.F_CrtYd); LY = {l: b.GetLayerID(l) for l in ('F.Cu', 'In1.Cu', 'In4.Cu')}
inC = lambda sh: CY.Collide(sh, 0)
OB = {l: [] for l in LY}; WHY = collections.Counter()
def obst(o, l):
    s = o.GetEffectiveShape(LY[l]); q = o.GetBoundingBox(); h = o.Type() == VT and o.GetViaType() == pcbnew.VIATYPE_THROUGH
    OB[l].append((q.GetLeft() / 1e6, q.GetTop() / 1e6, q.GetRight() / 1e6, q.GetBottom() / 1e6, s, short(o.GetNetname()), inC(s), h and P(o.GetPosition()), b.GetNetInfo().GetNetItem(o.GetNetname()).GetNetClassName()))
for o in list(b.GetTracks()) + list(b.GetPads()):
    for l in LY:
        if o.IsOnLayer(LY[l]): obst(o, l)
for z in b.Zones():
    if not z.IsTeardropArea() and not z.GetIsRuleArea():
        for l in LY:
            if z.IsOnLayer(LY[l]): q = z.GetBoundingBox(); OB[l].append((q.GetLeft() / 1e6, q.GetTop() / 1e6, q.GetRight() / 1e6, q.GetBottom() / 1e6, z.Outline(), short(z.GetNetname()), False, False, 'Power'))
def free(l, net, mate, pts, w):
    for a, c in zip(pts, pts[1:]):
        s = pcbnew.SHAPE_SEGMENT(V(a), V(c), round(w * 1e6)); ic = inC(s); x0, x1 = sorted((a[0], c[0])); y0, y1 = sorted((a[1], c[1]))
        for q in OB[l]:
            if q[5] == net or q[0] > x1 + .7 or q[2] < x0 - .7 or q[1] > y1 + .7 or q[3] < y0 - .7: continue
            lim = .1 if ic and q[6] or q[5] == mate else .5 if 'LowCurrent' in q[8] and l == 'F.Cu' else .2
            if q[4].Collide(s, round(lim * 1e6) - 1500): WHY[q[5]] += 1; return False
            if q[7]:
                d = pcbnew.SEG(V(a), V(c)).Distance(V(q[7])) / 1e6 - w / 2 - .15
                if d < .2: WHY[q[5]] += 1; return False
    return True
def order(n):
    """distance of each track of the half from its nearer end, along the copper"""
    ts = [t for t in T[n] if t.Type() != VT]; left = list(ts); ends = [P(p.GetPosition()) for p in b.GetPads() if short(p.GetNetname()) == n]; D = {}
    tot = ln(n)
    for e in ends[:2]:
        cur = e; d = 0; rest = list(ts)
        while rest:
            t, r = min(((t, r) for t in rest for r in (0, 1)), key=lambda z: math.dist(cur, P(z[0].GetEnd() if z[1] else z[0].GetStart())))
            if math.dist(cur, P(t.GetEnd() if r else t.GetStart())) > .3: break
            D[id(t)] = min(D.get(id(t), 1e9), d); d += t.GetLength() / 1e6; cur = P(t.GetStart() if r else t.GetEnd()); rest.remove(t)
    return D
bad = 0; made = []
for p, n in PR:
    d = ln(p) - ln(n)
    if abs(d) < LIM: print('%-10s %+.2f  as it is' % (p[:-2] if p[-2] == '_' else p, d)); continue
    s, o = (n, p) if d > 0 else (p, n); D = abs(d); W = .6; OD = order(s); best = None; WHY = collections.Counter()
    for R, t in ((R, t) for R in (.2, .15, .1) for t in T[s]):
        if best and R < best[-1] and R < .2: break
        R = min(R, D / 2.3) if R == .2 else R; full = (D + 4 * Q * R) / 2; less = [0] if R > .1 else [0, .02, .048]
        l = L(t.GetLayer())
        if t.Type() != pcbnew.PCB_TRACE_T or l not in LY or l != 'In4.Cu' and s[:2] not in ('SA', 'SB'): continue
        a, c = P(t.GetStart()), P(t.GetEnd()); ll = math.dist(a, c)
        if ll < W + 2 * R + .1 or min(abs(a[0] - c[0]), abs(a[1] - c[1])) > .002: continue
        u = ((c[0] - a[0]) / ll, (c[1] - a[1]) / ll); w = t.GetWidth() / 1e6
        for g in (1, -1):
            v = (-u[1] * g, u[0] * g); e_ = .35 if l == 'F.Cu' else .05; k = R + e_
            while k + W + R + e_ <= ll:
              for z_ in less:
                h = full - z_
                f = [(a[0] + u[0] * x + v[0] * y, a[1] + u[1] * x + v[1] * y) for x, y in ((k, 0), (k, h), (k + W, h), (k + W, 0))]
                if free(l, s, o, f, w):
                    near_ = OD.get(id(t), 99) + min(k, ll - k); sc = near_ + (0 if l != 'F.Cu' else 1) + 50 * z_ + (3 if near_ < 1.2 and ll < 3 else 0)     # not right at a via
                    if best is None or sc < best[0] - 1e-6: best = (sc, t, l, a, c, f, w, h, R)
              k += .1
    name = p[:-2] if p[-2] == '_' else p
    if not best: print('%-10s %+.2f  NO ROOM: %s needs a step %.2f high' % (name, d, s, h), WHY.most_common(4)); bad += 1; continue
    sc, t, l, a, c, f, w, h, R = best; print('%-10s %+.2f  %s step %.2f high on %s at (%.2f, %.2f), %.1f mm from the end' % (name, d, s, h, l, *f[0], sc))
    new = [a] + f + [c]; T[s].remove(t); off(t); track(s, l, new, w, R)
    T[s] = [z for z in b.GetTracks() if short(z.GetNetname()) == s]
    for z in T[s]:
        if z.IsOnLayer(LY[l]) and z.Type() != VT: obst(z, l)
print('no room', bad); mx = max((abs(ln(p) - ln(n)), p) for p, n in PR); print('largest difference now %.3f' % mx[0], mx[1])
if '-n' not in sys.argv: done(sys.argv[2])
