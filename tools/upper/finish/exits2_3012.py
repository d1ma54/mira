#!/usr/bin/env python3
"""exits2_3012.py IN OUT PLACES.json LEFT.json [SKIP.json] : stage 2 of straight pad exits (30.12.2026). The corner itself moves: the piece from the pad to the next via, pad or
joint is drawn anew. All paths of two or three straight pieces are tried (out of the pad centre, 90-degree turns first, then 45), every one is checked for clearance.
SKIP: pads left to a drawing by hand. Then: drops_silk.py with OUT.args, zone fill, DRC."""
import sys, os, json, math, collections, itertools; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lay; from lay import *
b = load(sys.argv[1]); D = json.load(open(sys.argv[3])); SKIP = set(json.load(open(sys.argv[5]))) if len(sys.argv) > 5 else set(); TR = pcbnew.PCB_TRACE_T; Q2 = math.sqrt(.5)
_n = lay.netof; lay.netof = lambda n: b.FindNet(n)
DIR = [(1, 0), (Q2, Q2), (0, 1), (-Q2, Q2), (-1, 0), (-Q2, -Q2), (0, -1), (Q2, -Q2)]; dot = lambda a, c: a[0] * c[0] + a[1] * c[1]; sub = lambda a, c: (a[0] - c[0], a[1] - c[1]); uni = lambda a: (a[0] / math.hypot(*a), a[1] / math.hypot(*a))
CY = {r: fp(r).GetCourtyard(pcbnew.F_CrtYd if not fp(r).IsFlipped() else pcbnew.B_CrtYd) for r in ('U201', 'U301', 'U302', 'U401', 'U501')}
def tang(a):
    s, m, e = P(a.GetStart()), P(a.GetMid()), P(a.GetEnd()); o = P(a.GetCenter())
    def tn(p): v = uni((-(p[1] - o[1]), p[0] - o[0])); return v if dot(v, sub(m, p)) > 0 else (-v[0], -v[1])
    u, v = tn(s), tn(e); d = u[0] * v[1] - u[1] * v[0]
    if abs(d) < 1e-3: return ((s[0] + e[0]) / 2, (s[1] + e[1]) / 2)
    k = ((e[0] - s[0]) * v[1] - (e[1] - s[1]) * v[0]) / d; return s[0] + u[0] * k, s[1] + u[1] * k
def items(net, l): return [t.Cast() for t in b.GetTracks() if t.Type() != VT and t.GetNetname() == net and L(t.GetLayer()) == l]
def stop(net, l, q, start):
    """a via or another pad with its middle at q"""
    for p in b.FindNet(net) and [p for p in b.GetPads() if p.GetNetname() == net and p.IsOnLayer(b.GetLayerID(l))]:
        if math.dist(P(p.GetPosition()), start) > .05 and p.GetEffectiveShape(b.GetLayerID(l)).Collide(V(q), 0): return p
    for v in b.GetTracks():
        if v.Type() == VT and v.GetNetname() == net and v.IsOnLayer(b.GetLayerID(l)) and math.dist(P(v.GetPosition()), q) < .6 * v.GetWidth(b.GetLayerID(l)) / 2e6: return v
def chain(I, net, l, c, first):
    """corners of the line from the pad centre c outward and the pieces it is made of; the last point is a via, a pad centre or a joint"""
    e = lambda t: (P(t.GetStart()), P(t.GetEnd())); t = first; a, z = e(t)
    if math.dist(a, c) > math.dist(z, c): a, z = z, a
    pts = [c]; own = [t]; w = t.GetWidth() / 1e6
    if t.Type() == ARC: pts.append(tang(t))
    for _ in range(12):
        s = stop(net, l, z, c)
        if s: pts.append(P(s.GetPosition()) if s.Type() == VT or math.dist(P(s.GetPosition()), z) < .3 else z); return pts, own, w, s
        n = [o for o in I if not any(o is x for x in own) and min(math.dist(q, z) for q in e(o)) < .003]
        if len(n) != 1 or abs(n[0].GetWidth() / 1e6 - w) > .002: pts.append(z); return pts, own, w, None
        if t.Type() == TR and n[0].Type() == TR: pts.append(z)
        t = n[0]; own.append(t); a, z = e(t)
        if math.dist(z, pts[-1]) < 1e-9 or min(math.dist(z, q) for o in own[:-1] for q in e(o)) < .003: a, z = z, a
        if t.Type() == ARC: pts.append(tang(t))
    return None
def clean(p):
    o = [p[0]]
    for i in range(1, len(p) - 1):
        if math.dist(p[i], o[-1]) > .004 and abs((p[i][0] - o[-1][0]) * (p[i + 1][1] - p[i][1]) - (p[i][1] - o[-1][1]) * (p[i + 1][0] - p[i][0])) > .003 * math.dist(p[i], o[-1]) * math.dist(p[i + 1], p[i]): o.append(p[i])
    return o + [p[-1]]
def outside(sh, c, q):
    """length of the piece c-q that lies outside the shape"""
    n = max(2, int(math.dist(c, q) / .01)); k = 0
    while k <= n and sh.Collide(V((c[0] + (q[0] - c[0]) * k / n, c[1] + (q[1] - c[1]) * k / n)), 0): k += 1
    return math.dist(c, q) * (1 - k / n), math.dist(c, q) * k / n
done_, left, n = set(), [], 0
for r in sorted(D, key=lambda r: (r['net'], r['pad'])):
    k = (r['pad'], r['lay'], tuple(r['a']), tuple(r['e']))
    if r['pad'] in SKIP or r['pad'][0] in 'CRU' and 700 <= int(''.join(c for c in r['pad'].split('.')[0] if c.isdigit())) < 2300: left.append(dict(r, why='by hand')); continue
    l, net = r['lay'], r['net']; I = items(net, l); lid = b.GetLayerID(l); e = lambda t: {P(t.GetStart()), P(t.GetEnd())}
    f = [t for t in I if e(t) == {tuple(r['a']), tuple(r['e'])}]
    if not f: continue                                        # already drawn anew together with its neighbour
    ch = chain(I, net, l, tuple(r['c']), f[0])
    if not ch: left.append(dict(r, why='no chain')); continue
    pts, own, w, end = ch; pts = clean(pts); pad = next(p for p in fp(r['pad'].split('.')[0]).Pads() if p.GetNumber() == r['pad'].split('.', 1)[1] and math.dist(P(p.GetPosition()), r['c']) < .01); sh = pad.GetEffectiveShape(lid)
    # pieces that lead back from the first piece to the pad centre and lie under it go too
    inner = [t for t in I if t.Type() == TR and not any(t is o for o in own) and all(sh.Collide(V(q), 0) for q in e(t)) and any(math.dist(q, z) < .003 for q in e(t) for z in (tuple(r['a']), tuple(r['e'])))]
    if len(inner) > 1: left.append(dict(r, why='fork in the pad')); continue
    esh = end.GetEffectiveShape(lid) if end is not None and end.Type() != VT else None
    x0, x1, y0, y1 = [f(q[i] for q in pts) for i, f in ((0, min), (0, max), (1, min), (1, max))]; bb = pcbnew.BOX2I(V((x0 - 1.2, y0 - 1.2)), V((x1 - x0 + 2.4, y1 - y0 + 2.4)))
    OB = []; ends = [V(q) for q in pts]
    for o in list(b.GetTracks()) + list(b.GetPads()):
        if o.GetNetCode() == pad.GetNetCode() or not o.IsOnLayer(lid) or not bb.Intersects(o.GetBoundingBox()): continue
        oc = .2
        for u, cy in CY.items():
            if cy.Contains(o.GetPosition() if o.Type() != TR else o.GetStart()) and (u == 'U201' and cy.Contains(V(pts[0])) or u != 'U201' and o.Type() == VT): oc = .1
        OB.append((o.GetEffectiveShape(lid), oc))
    old = [min([99] + [k * .01 for k in range(0, 30) if s.Collide(pcbnew.SEG(V(p), V(q)), round((w / 2 + k * .01) * 1e6))]) for s, _ in OB for p, q in [None] * 0]
    def ok(P1):
        for p, q in zip(P1, P1[1:]):
            g = pcbnew.SEG(V(p), V(q))
            for s, c in OB:
                if s.Collide(g, round((w / 2 + c - .002) * 1e6)): return False
        return True
    best = None; supply = w > .11
    for j in range(1, min(len(pts), 5)):
        Z = pts[j]; last = uni(sub(pts[j], pts[j - 1])) if j < len(pts) - 1 or end is None else None; tail = pts[j + 1:]; c = pts[0]; v = sub(Z, c)
        C = [[c, Z]] if any(dot(uni(v), d) > .99999 for d in DIR) and not last else []
        for a, z in itertools.product(DIR, DIR):
            if last and dot(z, last) < .9999: continue
            x = a[0] * z[1] - a[1] * z[0]
            if abs(x) > .1:
                m = (v[0] * z[1] - v[1] * z[0]) / x; h = (a[0] * v[1] - a[1] * v[0]) / x
                if m > .05 and h > .02 and dot(a, z) > -.1: C.append([c, (c[0] + a[0] * m, c[1] + a[1] * m), Z])
        for a, m, z in itertools.product(DIR, DIR, DIR):
            if last and dot(z, last) < .9999 or dot(a, m) < -.1 or dot(m, z) < -.1 or dot(a, m) > .999 or dot(m, z) > .999: continue
            x = m[0] * z[1] - m[1] * z[0]
            for i in range(4, 60):
                s = i * .025; p = (c[0] + a[0] * s, c[1] + a[1] * s); q = sub(Z, p); g, h = (q[0] * z[1] - q[1] * z[0]) / x, (m[0] * q[1] - m[1] * q[0]) / x
                if g > .05 and h > .02: C.append([c, p, (p[0] + m[0] * g, p[1] + m[1] * g), Z])
        for p in C:
            p = clean(p + tail)
            if len(p) < 2: continue
            o1, _ = outside(sh, p[0], p[1]); o2 = outside(esh, p[-1], p[-2])[0] if esh is not None else 9 if end is not None else math.dist(p[-1], p[-2])
            R = []; seg = [math.dist(x, y) for x, y in zip(p, p[1:])]; room = [o1 - .1] + [x / 2 for x in seg[1:-1]] + [min(o2 - .1, seg[-1]) if esh is not None else seg[-1] * .9] if len(p) > 2 else []
            if len(p) > 2 and seg[0] == 0: continue
            bad = 0; turn90 = 0
            for i in range(1, len(p) - 1):
                u, h = uni(sub(p[i], p[i - 1])), uni(sub(p[i + 1], p[i])); t = math.tan(math.acos(max(-1, min(1, dot(u, h)))) / 2)
                rr = min(room[i - 1], room[i]) / t; rr = min(.5, rr); turn90 += t > .9; R.append(rr); bad += max(0, 1.2 * w - rr) * 4 + max(0, .25 - rr)
                if rr < .8 * w or t > 1.05: bad = 99; break
            if bad >= 99 or len(p) == 2 and o1 < .1: continue
            u = uni(sub(p[1], p[0])); diag = min(abs(u[0]), abs(u[1])) > .01; ln = sum(seg); l45 = sum(s for s, x, y in zip(seg, p, p[1:]) if min(abs(x[0] - y[0]), abs(x[1] - y[1])) > .01)
            # out of the pad centre is the wish, a slanted way out the second choice; the bigger the arcs the better
            cost = ln + bad * 1.5 + 1.2 * diag + .25 * (len(p) - 2) + (.6 if supply else .15) * l45 + .8 * max(0, .15 - o1) * 4
            if esh is not None: h = uni(sub(p[-1], p[-2])); cost += 1.2 * (min(abs(h[0]), abs(h[1])) > .01)
            if (best is None or cost < best[0] - 1e-6) and ok(p[:len(p) - max(0, len(tail) - 1)]): best = (cost, p, R)
    if best and sum(math.dist(x, y) for x, y in zip(best[1], best[1][1:])) - sum(math.dist(x, y) for x, y in zip(pts, pts[1:])) > .62: best = None          # a loop is worse than a short exit
    if not best: left.append(dict(r, why='no path', pts=pts)); continue
    was = sum(math.dist(x, y) for x, y in zip(pts, pts[1:])); now = sum(math.dist(x, y) for x, y in zip(best[1], best[1][1:]))
    for t in own + inner: off(t)
    track(net, l, best[1], w, [math.floor(x * 200) / 200 for x in best[2]]); lay.RECT.setdefault(short(net), []).extend(lay.RECT.pop(net, []) if '/' in net else []); n += 1
    print(r['pad'], short(net), l[0], w, 'was', [tuple(round(z, 2) for z in q) for q in pts], 'now', [tuple(round(z, 2) for z in q) for q in best[1]], 'R', [round(x, 2) for x in best[2]], 'len %+.2f' % (now - was))
for net, l in (('Net-(D510-K2)', 'B.Cu'), ('Net-(D422-K1{slash}A2)', 'F.Cu')):          # drawn twice by the stages: one stays
    I = [t for t in b.GetTracks() if t.Type() == TR and t.GetNetname() == net and L(t.GetLayer()) == l]; gone = []
    for t in I:
        for o in I:
            if o is t or any(o is g for g in gone) or o.GetWidth() != t.GetWidth() or o.GetLength() < t.GetLength(): continue
            if o.HitTest(t.GetStart(), -o.GetWidth() // 2 + 2000) and o.HitTest(t.GetEnd(), -o.GetWidth() // 2 + 2000): gone.append(t); break
    print(net, 'doubles removed', len(gone)); [b.Delete(t) for t in gone]
json.dump(left, open(sys.argv[4], 'w')); print('drawn anew', n, 'left', len(left), [(q['pad'], q['why']) for q in left]); done(sys.argv[2])
