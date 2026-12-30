#!/usr/bin/env python3
"""exits_3012.py IN OUT PLACES.json LEFT.json : stage 1 of straight pad exits (30.12.2026, asked by the project manager). PLACES comes from exits.py.
A turn that begins at the edge of a pad gets a smaller arc, so that the track first goes straight out of the pad. The corner stays where it is; both arcs of a
T-joint keep one radius. Where even an arc of radius MIN track widths does not fit, the place goes to LEFT: the corner itself has to move.
Then: drops_silk.py with OUT.args, zone fill, DRC."""
import sys, os, json, math, collections; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lay; from lay import *
b = load(sys.argv[1]); D = json.load(open(sys.argv[3])); MIN = .95; NEED = lambda w: max(.1, min(.2, w / 2)); TR = pcbnew.PCB_TRACE_T
T = collections.defaultdict(list)
for t in b.GetTracks():
    if t.Type() != VT: T[t.GetNetname(), L(t.GetLayer())].append(t.Cast())
def tang(a):
    """both ends of an arc, each with the direction to the corner; the corner; the tangent length"""
    s, m, e = P(a.GetStart()), P(a.GetMid()), P(a.GetEnd()); o = P(a.GetCenter())
    def tn(p):
        v = (-(p[1] - o[1]), p[0] - o[0]); n = math.hypot(*v); v = (v[0] / n, v[1] / n); return v if v[0] * (m[0] - p[0]) + v[1] * (m[1] - p[1]) > 0 else (-v[0], -v[1])
    u, v = tn(s), tn(e); d = u[0] * v[1] - u[1] * v[0]
    if abs(d) < 1e-3: return None
    k = ((e[0] - s[0]) * v[1] - (e[1] - s[1]) * v[0]) / d; return (s, u), (e, v), (s[0] + u[0] * k, s[1] + u[1] * k), k
want = {}; left = []; arcs = {}
for r in D:
    I = T[r['net'], r['lay']]; ends = lambda t: (P(t.GetStart()), P(t.GetEnd())); A = [t for t in I if t.Type() == ARC and ({*ends(t)} == {tuple(r['a']), tuple(r['e'])} if r['kind'] == 'arc' else min(math.dist(q, r['e']) for q in ends(t)) < .003)]
    pad = next(p for p in fp(r['pad'].split('.')[0]).Pads() if p.GetNumber() == r['pad'].split('.', 1)[1] and math.dist(P(p.GetPosition()), r['c']) < .01); sh = pad.GetEffectiveShape(b.GetLayerID(r['lay']))
    if not A: left.append(dict(r, why='sharp')); continue
    for a in A:
        g = tang(a)
        if not g: left.append(dict(r, why='flat arc')); continue
        (s, u), (e, v), C, k = g; base = r['a'] if r['kind'] == 'arc' else r['e']; p, w = (s, u) if math.dist(s, base) < math.dist(e, base) else (e, v); W = r['w']; tn2 = k / (a.GetRadius() / 1e6)          # tan(half of the turn)
        x = .0
        while x < 3 and sh.Collide(V((C[0] - w[0] * x, C[1] - w[1] * x)), 0) is False: x += .002          # from the corner back to the pad edge
        offc = abs((r['c'][0] - p[0]) * w[1] - (r['c'][1] - p[1]) * w[0]); room = x; R = (room - NEED(W)) / tn2; q = dict(r, room=round(room, 3), R=round(a.GetRadius() / 1e6, 3), Rmax=round(R, 3), th=round(math.degrees(2 * math.atan(tn2))), C=[round(z, 3) for z in C], off=round(offc, 3))
        if offc > .06: left.append(dict(q, why='beside the centre')); continue
        if R < MIN * W and room - .1 >= .7 * W * tn2: R = (room - .1) / tn2          # a wide track: .1 mm straight is enough
        if R < .7 * W: left.append(dict(q, why='no room')); continue
        i = a.m_Uuid.AsString(); arcs[i] = a; want[i] = min(want.get(i, 9), R, a.GetRadius() / 1e6); q['i'] = i
for (n, l), I in T.items():          # one radius on both sides of a T-joint
    G = collections.defaultdict(list)
    for a in I:
        if a.Type() == ARC and (g := tang(a)): G[round(g[2][0], 2), round(g[2][1], 2)].append(a)
    for A in G.values():
        w = [want[a.m_Uuid.AsString()] for a in A if a.m_Uuid.AsString() in want]
        if w and len(A) > 1:
            for a in A: arcs[a.m_Uuid.AsString()] = a; want[a.m_Uuid.AsString()] = min(min(w), a.GetRadius() / 1e6)
def covered(I, p, q, w):
    for i in range(1, 8):
        z = (p[0] + (q[0] - p[0]) * i / 8, p[1] + (q[1] - p[1]) * i / 8)
        for t in I:
            if t.Type() != TR or t.GetWidth() / 1e6 < w - .001: continue
            a, e = P(t.GetStart()), P(t.GetEnd()); m = math.dist(a, e)
            if m and 0 <= (k := ((z[0] - a[0]) * (e[0] - a[0]) + (z[1] - a[1]) * (e[1] - a[1])) / m / m) <= 1 and math.dist(z, (a[0] + k * (e[0] - a[0]), a[1] + k * (e[1] - a[1]))) < .004: break
        else: return False
    return True
n = 0
for i, R in want.items():
    a = arcs[i]; R = math.floor(R * 200) / 200; r0 = a.GetRadius() / 1e6
    if R > r0 - .004: continue
    I = T[a.GetNetname(), L(a.GetLayer())]; (s, u), (e, v), C, k = tang(a); t = k / r0 * R; w = a.GetWidth() / 1e6; new = []
    for p, z in ((s, u), (e, v)):
        q = (C[0] - z[0] * t, C[1] - z[1] * t); new.append(q)
        if covered(I, p, q, w): continue
        c = []
        for o in I:
            if o is a or o.Type() != TR: continue
            for f, g in ((P(o.GetStart()), P(o.GetEnd())), (P(o.GetEnd()), P(o.GetStart()))):
                if math.dist(f, p) < .002 and (m := math.dist(f, g)) > .003 and ((f[0] - g[0]) * z[0] + (f[1] - g[1]) * z[1]) / m > .9999: c.append((o, f))
        if len(c) == 1 and abs(c[0][0].GetWidth() / 1e6 - w) < .001 and sum(min(math.dist(P(o.GetStart()), p), math.dist(P(o.GetEnd()), p)) < .002 for o in I) == 2: o, f = c[0]; o.SetEnd(V(q)) if math.dist(P(o.GetEnd()), p) < .002 else o.SetStart(V(q))
        else: o = pcbnew.PCB_TRACK(b); o.SetStart(V(p)); o.SetEnd(V(q)); o.SetWidth(a.GetWidth()); o.SetLayer(a.GetLayer()); o.SetNet(a.GetNet()); b.Add(o); I.append(o)
    h = (-u[0] - v[0], -u[1] - v[1]); m = math.hypot(*h); th = math.atan(k / r0); d = R / math.cos(th) - R; a.SetStart(V(new[0])); a.SetMid(V((C[0] + h[0] / m * d, C[1] + h[1] / m * d))); a.SetEnd(V(new[1])); mark(a.GetNetname(), C, s, e); n += 1
json.dump(left, open(sys.argv[4], 'w')); print('arcs made smaller', n, 'left', collections.Counter(q['why'] for q in left)); done(sys.argv[2])
