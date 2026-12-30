#!/usr/bin/env python3
"""waves.py BOARD [--json FILE] [-v] : how straight the tracks are (30.12.2026, asked by the project manager). Copper of every net on every layer is cut into lines
between pads, vias and joints; every line becomes its corners (arcs = the corner of their tangents). Counts corners, and jogs: two turns to opposite sides with a short
piece between them (a step or a wave). `need` is the smallest number of corners a line of 0/45/90 degrees could have between the same ends without obstacles."""
import sys, math, json, collections, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); VT, AT = pcbnew.PCB_VIA_T, pcbnew.PCB_ARC_T; P = lambda v: (v.x / 1e6, v.y / 1e6); K = lambda q: (round(q[0] * 200), round(q[1] * 200))
def tang(a):
    s, e, o = P(a.GetStart()), P(a.GetEnd()), P(a.GetCenter()); u, v = (-(s[1] - o[1]), s[0] - o[0]), (-(e[1] - o[1]), e[0] - o[0]); d = u[0] * v[1] - u[1] * v[0]
    if abs(d) < 1e-9: return ((s[0] + e[0]) / 2, (s[1] + e[1]) / 2)
    k = ((e[0] - s[0]) * v[1] - (e[1] - s[1]) * v[0]) / d; return (s[0] + u[0] * k, s[1] + u[1] * k)
def lines(b):
    G = collections.defaultdict(list); A = collections.defaultdict(list)
    for t in b.GetTracks():
        if t.Type() == VT:
            for l in b.GetEnabledLayers().CuStack():
                if t.IsOnLayer(l): A[t.GetNetname(), l].append((P(t.GetPosition()), .06))
        else: G[t.GetNetname(), t.GetLayer()].append(t)
    for p in b.GetPads():
        for l in p.GetLayerSet().CuStack(): A[p.GetNetname(), l].append((P(p.GetPosition()), .03))
    out = []
    for (n, l), T in G.items():
        node = {}; adj = collections.defaultdict(list); an = A.get((n, l), ())
        def nid(q):
            k = K(q)
            for i in (0, -1, 1):
                for j in (0, -1, 1):
                    if (k[0] + i, k[1] + j) in node: return node[k[0] + i, k[1] + j]
            node[k] = k; return k
        E = []
        for t in T: a, e = nid(P(t.GetStart())), nid(P(t.GetEnd())); E.append((a, e, t)); adj[a].append(len(E) - 1); adj[e].append(len(E) - 1)
        stop = {k for k in adj if len(adj[k]) != 2 or any(math.dist((k[0] / 200, k[1] / 200), q) < r for q, r in an)}; used = set()
        for s in list(stop) + list(adj):
            for i in adj[s]:
                if i in used: continue
                path = [s]; own = []; c = s
                while i not in used:
                    used.add(i); a, e, t = E[i]; own.append((t, a == c)); c = e if a == c else a; path.append(c)
                    if c in stop: break
                    nx = [j for j in adj[c] if j not in used]
                    if not nx: break
                    i = nx[0]
                if own: out.append((n, l, own, s in stop, c in stop))
    return out
def corners(own):
    t, f = own[0]; pts = [P(t.GetStart() if f else t.GetEnd())]
    for t, f in own:
        if t.Type() == AT: pts.append(tang(t))
        pts.append(P(t.GetEnd() if f else t.GetStart()))
    o = [pts[0]]
    for q in pts[1:]:
        if math.dist(q, o[-1]) > .004: o.append(q)
    i = 1
    while i < len(o) - 1:
        a, c, e = o[i - 1:i + 2]; u, v = (c[0] - a[0], c[1] - a[1]), (e[0] - c[0], e[1] - c[1])
        if abs(u[0] * v[1] - u[1] * v[0]) < .035 * math.hypot(*u) * math.hypot(*v) and u[0] * v[0] + u[1] * v[1] > 0: del o[i]
        else: i += 1
    return o
def turns(p):
    r = []
    for a, c, e in zip(p, p[1:], p[2:]): u, v = (c[0] - a[0], c[1] - a[1]), (e[0] - c[0], e[1] - c[1]); r.append(math.degrees(math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])))
    return r
if __name__ == '__main__':
    R = []; tot = collections.defaultdict(lambda: [0, 0, 0, 0])
    for n, l, own, s, e in lines(b):
        p = corners(own); t = turns(p); ln = sum(math.dist(x, y) for x, y in zip(p, p[1:])); jog = sum(1 for i in range(len(t) - 1) if t[i] * t[i + 1] < 0 and math.dist(p[i + 1], p[i + 2]) < 1.5)
        dx, dy = abs(p[0][0] - p[-1][0]), abs(p[0][1] - p[-1][1]); need = 0 if min(dx, dy) < .005 or abs(dx - dy) < .005 else 1
        R.append(dict(net=n, lay=b.GetLayerName(l), w=own[0][0].GetWidth() / 1e6, n=len(t), jog=jog, need=need, len=round(ln, 2), pts=[(round(x, 3), round(y, 3)) for x, y in p])); q = tot[b.GetLayerName(l)]; q[0] += 1; q[1] += len(t); q[2] += jog; q[3] += need
    for l, q in tot.items(): print(l, 'lines', q[0], 'corners', q[1], 'jogs', q[2], 'smallest possible', q[3])
    if '--json' in sys.argv: json.dump(R, open(sys.argv[sys.argv.index('--json') + 1], 'w'))
