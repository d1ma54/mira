#!/usr/bin/env python3
"""square.py IN OUT [--min 0.3] [--nets REGEX] : diagonals that ortho.cpp does not touch (supplies, ground, courses below the upper zone) become right angles where the clearances allow (30.12.2026).
A diagonal between two square legs: the legs are led to their crossing (one 90-degree corner) or, when they are parallel, joined by a square step. A diagonal that ends on a pad, via or joint starts there.
Left alone: LVDS pairs, the short 45-degree links between a ball of the FPGA and its via, steps smaller than 0.35 mm (a square step so small is worse than the slant)."""
import sys, math, collections, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); MIN = float(sys.argv[sys.argv.index('--min') + 1]) if '--min' in sys.argv else .3; STEP = .35; ONLY = sys.argv[sys.argv.index('--nets') + 1] if '--nets' in sys.argv else ''
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'geo.py')).read())
NET = collections.defaultdict(list)
for t in ALL: NET[t.GetNetname()].append(t)
PN = collections.defaultdict(list)
for p in PD: PN[p.GetNetname()].append(p)
near = lambda a, c: math.dist(a, c) < .003
def at(net, l, q, but): return [t for t in NET[net] if t.Type() != VT and t.GetLayer() == l and t not in but and (near(P(t.GetStart()), q) or near(P(t.GetEnd()), q))]
def hard(net, l, q, but):              # something else hangs on this point
    if any(t.Type() == VT and t.IsOnLayer(l) and math.dist(P(t.GetPosition()), q) < t.GetWidth(l) / 2e6 for t in NET[net]) or any(p.IsOnLayer(l) and p.HitTest(V(q)) for p in PN[net]): return True
    return any(t.Type() != VT and t.GetLayer() == l and t not in but and t.HitTest(V(q), 1000) for t in NET[net])
def axis(t): a, c = P(t.GetStart()), P(t.GetEnd()); return 'h' if abs(a[1] - c[1]) < .004 else 'v' if abs(a[0] - c[0]) < .004 else None
def tang(a):
    s, e, o = P(a.GetStart()), P(a.GetEnd()), P(a.GetCenter()); u, v = (-(s[1] - o[1]), s[0] - o[0]), (-(e[1] - o[1]), e[0] - o[0]); d = u[0] * v[1] - u[1] * v[0]; k = ((e[0] - s[0]) * v[1] - (e[1] - s[1]) * v[0]) / d; return (s[0] + u[0] * k, s[1] + u[1] * k)
other = lambda t, q: P(t.GetEnd()) if near(P(t.GetStart()), q) else P(t.GetStart())
def side(net, l, t, q):                # -> corner, far end of the square leg, its direction, tracks used
    n = at(net, l, q, [t])
    if hard(net, l, q, [t] + n) or len(n) != 1: return q, q, None, []
    n = n[0]
    if n.Type() == AT:
        r = other(n, q); m = at(net, l, r, [n])
        if hard(net, l, r, [n] + m) or len(m) != 1 or m[0].Type() == AT or not axis(m[0]) or m[0].GetWidth() != t.GetWidth(): return None
        return tang(n), other(m[0], r), axis(m[0]), [n, m[0]]
    if not axis(n) or n.GetWidth() != t.GetWidth(): return q, q, None, []
    return q, other(n, q), axis(n), [n]
def fillet(a, c, d, r):
    L, M = math.dist(a, c), math.dist(c, d); u = [(a[k] - c[k]) / L for k in (0, 1)]; v = [(d[k] - c[k]) / M for k in (0, 1)]; p, q = [tuple(c[k] + x[k] * r for k in (0, 1)) for x in (u, v)]; o = tuple(c[k] + (u[k] + v[k]) * r for k in (0, 1)); return p, q, tuple(o[k] - (u[k] + v[k]) * r / math.sqrt(2) for k in (0, 1)), o
def edge(net, l, a, to):               # from the pad centre to 0.1 mm outside the pad, or 0.12 mm where there is no pad
    for p in PN[net]:
        if p.IsOnLayer(l) and p.HitTest(V(a)):
            q = bb(p); d = (to[0] - a[0], to[1] - a[1]); return .105 + ((q[2] - a[0] if d[0] > 0 else a[0] - q[0]) if abs(d[0]) > abs(d[1]) else (q[3] - a[1] if d[1] > 0 else a[1] - q[1]))
    return .12
def draw(pts, w, sup, net, l):                 # corners as large as the legs allow
    n = len(pts); L = [math.dist(a, c) for a, c in zip(pts, pts[1:])]; r = [0] + [0.] * (n - 2) + [0]; top = 1.0 if sup else .8; e0, e1 = edge(net, l, pts[0], pts[1]), edge(net, l, pts[-1], pts[-2])
    for k in range(1, n - 1): r[k] = min(top, L[k - 1] / (2 if k > 1 else 1) - (0 if k > 1 else e0), L[k] / (2 if k < n - 2 else 1) - (0 if k < n - 2 else e1))
    if any(x < max(.1, w / 2) for x in r[1:-1]): return None
    el = []; line = [pts[0]]; last = pts[0]
    for k in range(1, n - 1):
        p, q, m, o = fillet(pts[k - 1], pts[k], pts[k + 1], r[k])
        if math.dist(last, p) > .002: el.append((last, p, None))
        el.append((p, q, m)); A = math.atan2(p[1] - o[1], p[0] - o[0]); Z = math.atan2(q[1] - o[1], q[0] - o[0]); D = (Z - A + math.pi) % (2 * math.pi) - math.pi; line += [(o[0] + r[k] * math.cos(A + D * i / 24), o[1] + r[k] * math.sin(A + D * i / 24)) for i in range(25)]; last = q
    if math.dist(last, pts[-1]) > .002: el.append((last, pts[-1], None))
    return el, line + [pts[-1]]
def clean(p):
    o = [p[0]]
    for q in p[1:]:
        if math.dist(q, o[-1]) < .004: continue
        if len(o) > 1 and (abs(o[-1][0] - o[-2][0]) < .004 and abs(q[0] - o[-1][0]) < .004 and (q[1] - o[-1][1]) * (o[-1][1] - o[-2][1]) > 0 or abs(o[-1][1] - o[-2][1]) < .004 and abs(q[1] - o[-1][1]) < .004 and (q[0] - o[-1][0]) * (o[-1][0] - o[-2][0]) > 0): o[-1] = q
        elif len(o) > 1 and (abs(o[-1][0] - o[-2][0]) < .004 and abs(q[0] - o[-1][0]) < .004 or abs(o[-1][1] - o[-2][1]) < .004 and abs(q[1] - o[-1][1]) < .004): return None    # turns back on itself
        else: o.append(q)
    return o
res = collections.Counter(); MARK = collections.defaultdict(list); LEFT = []
def todo():
    r = []
    for t in b.GetTracks():
        if t.Type() in (VT, AT): continue
        if ONLY and not __import__('re').search(ONLY, t.GetNetname()): continue
        a, c = P(t.GetStart()), P(t.GetEnd()); dx, dy = abs(a[0] - c[0]), abs(a[1] - c[1])
        if min(dx, dy) < .1 or math.hypot(dx, dy) < MIN or CLS.get(t.GetNetname()) == 'LVDS' or __import__('re').search(r'/(S[AB]_(D[PN]\d|DCO_|FCO_|CLK_)|TX\d_|RX\d_|TRIG_|LINK_CLK_)', t.GetNetname()): continue
        if math.hypot(dx, dy) < .8 and UB[0] < a[0] < UB[2] and UB[1] < a[1] < UB[3] and UB[0] < c[0] < UB[2] and UB[1] < c[1] < UB[3]: res['ball link'] += 1; continue
        r.append(t)
    return sorted(r, key=lambda t: -t.GetLength())
for t in todo():
    net, l, w = t.GetNetname(), t.GetLayer(), t.GetWidth() / 1e6; a, c = P(t.GetStart()), P(t.GetEnd()); s1, s2 = side(net, l, t, a), side(net, l, t, c); info = (round(t.GetLength() / 1e6, 2), b.GetLayerName(l), net.split('/')[-1], tuple(round(z, 2) for z in a + c))
    if not s1 or not s2: LEFT.append(('shape', *info)); continue
    (k1, f1, d1, u1), (k2, f2_, d2, u2_) = s1, s2; dx, dy = abs(k1[0] - k2[0]), abs(k1[1] - k2[1]); cand = []
    H = lambda y: ((f1[0], f1[1]), (f1[0], y), (f2_[0], y), (f2_[0], f2_[1]))
    xs = lambda i: [min(k1[i], k2[i]) + abs(k1[i] - k2[i]) * z for z in (.5, .35, .65, .2, .8, 0, 1)] + [min(k1[i], k2[i]) - z for z in (.2, .4, .7, 1., 1.5)] + [max(k1[i], k2[i]) + z for z in (.2, .4, .7, 1., 1.5)]
    if (d1, d2) in (('h', 'v'), (None, 'v'), ('h', None), (None, None)): cand.append([f1, (f2_[0], f1[1]), f2_])
    if (d1, d2) in (('v', 'h'), (None, 'h'), ('v', None), (None, None)): cand.append([f1, (f1[0], f2_[1]), f2_])
    if min(dx, dy) >= STEP:
        if 'v' not in (d1, d2): cand += [[f1, (x, f1[1]), (x, f2_[1]), f2_] for x in xs(0)]
        if 'h' not in (d1, d2): cand += [[f1, (f1[0], y), (f2_[0], y), f2_] for y in xs(1)]
    if not cand: LEFT.append(('small step', *info)); continue
    me = [t] + u1 + u2_; ok = None
    for q in cand:
        q = clean(q)
        if not q or len(q) < 2: continue
        z = draw(q, w, w >= .2, net, l) if len(q) > 2 else ([(q[0], q[1], None)], q)
        if z and free(net, l, z[1], w, {id(o) for o in me}): ok = z; break
    if not ok: LEFT.append(('no room', *info)); continue
    for o in me: MARK[net] += [P(o.GetStart()), P(o.GetEnd())]; unreg(o); b.Remove(o); KEEP.append(o); NET[net].remove(o)
    for p, q, m in ok[0]:
        o = pcbnew.PCB_ARC(b) if m else pcbnew.PCB_TRACK(b); o.SetStart(V(p)); o.SetEnd(V(q)); m and o.SetMid(V(m)); o.SetWidth(round(w * 1e6)); o.SetLayer(l); o.SetNet(b.FindNet(net)); b.Add(o); reg(o); NET[net].append(o); MARK[net] += [p, q]
    res['done'] += 1
off = 0
for z in list(b.Zones()):
    if z.IsTeardropArea() and any(math.dist(P(z.GetBoundingBox().GetCenter()), q) < .9 for q in MARK.get(z.GetNetname(), ())): b.Remove(z); KEEP.append(z); off += 1
b.Save(sys.argv[2])
import os
old = open(sys.argv[1] + '.args').read() + ' ' if os.path.exists(sys.argv[1] + '.args') else ''
open(sys.argv[2] + '.args', 'w').write(old + ' '.join('--in "%s" "%s"' % (';'.join('%.2f,%.2f,%.2f,%.2f' % (x - .95, y - .95, x + .95, y + .95) for x, y in {(round(x, 2), round(y, 2)) for x, y in qs}), n.split('/')[-1]) for n, qs in MARK.items()))
print(dict(res), 'teardrops off', off); print('left', dict(collections.Counter(x[0] for x in LEFT)))
if '-v' in sys.argv: [print(*x) for x in sorted(LEFT, key=lambda x: -x[1])]
