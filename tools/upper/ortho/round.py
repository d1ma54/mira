#!/usr/bin/env python3
"""round.py IN OUT : after ortho.cpp and square.py. Takes out doubles and pieces lying inside a longer one, rounds the 90-degree turns that are still sharp
and gives square T-joints two equal arcs (2.5 widths, less where the neighbours are near) (30.12.2026)."""
import sys, os, math, collections, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'geo.py')).read())
MARK = collections.defaultdict(list); res = collections.Counter()
def away(t): unreg(t); b.Remove(t); KEEP.append(t); NL[t.GetNetname(), t.GetLayer()].remove(t); MARK[t.GetNetname()] += [P(t.GetStart()), P(t.GetEnd())]
def put(net, l, a, c, w, m=None):
    o = pcbnew.PCB_ARC(b) if m else pcbnew.PCB_TRACK(b); o.SetStart(V(a)); o.SetEnd(V(c)); m and o.SetMid(V(m)); o.SetWidth(round(w * 1e6)); o.SetLayer(l); o.SetNet(b.FindNet(net)); b.Add(o); reg(o); NL[net, l].append(o); MARK[net] += [a, c]; return o
NL = collections.defaultdict(list); VI = collections.defaultdict(list); seen = {}
for t in ALL:
    if t.Type() == VT:
        k = (t.GetNetname(), t.GetPosition().x, t.GetPosition().y, t.TopLayer(), t.BottomLayer())
        if k in seen: unreg(t); b.Remove(t); KEEP.append(t); res['double via'] += 1
        else: seen[k] = 1; VI[t.GetNetname()].append(t)
    else: NL[t.GetNetname(), t.GetLayer()].append(t)
def on(p, a, c, tol=.0012):
    L = math.dist(a, c); u = ((c[0] - a[0]) / L, (c[1] - a[1]) / L); s = (p[0] - a[0]) * u[0] + (p[1] - a[1]) * u[1]; return -.0003 <= s <= L + .0003 and abs((p[0] - a[0]) * u[1] - (p[1] - a[1]) * u[0]) < tol
for key, I in list(NL.items()):
    if key[0] == 'GND': continue
    for t in sorted(I, key=lambda t: t.GetLength()):
        for o in list(NL[key]):
            if o is t or t not in NL[key]: continue
            if t.Type() == AT:
                if o.Type() == AT and {(t.GetStart().x, t.GetStart().y), (t.GetEnd().x, t.GetEnd().y)} == {(o.GetStart().x, o.GetStart().y), (o.GetEnd().x, o.GetEnd().y)} and t.GetMid() == o.GetMid(): away(t); res['double arc'] += 1; break
            elif o.Type() != AT and o.GetLength() >= t.GetLength() and o.GetLength() > 2000 and abs(o.GetWidth() - t.GetWidth()) < 100 and on(P(t.GetStart()), P(o.GetStart()), P(o.GetEnd())) and on(P(t.GetEnd()), P(o.GetStart()), P(o.GetEnd())): away(t); res['inside'] += 1; break
PNL = collections.defaultdict(list)
for p in PD: PNL[p.GetNetname()].append(p)
def anchored(net, l, q): return any(v.IsOnLayer(l) and math.dist(P(v.GetPosition()), q) < v.GetWidth(l) / 2e6 for v in VI[net]) or any(p.IsOnLayer(l) and p.HitTest(V(q)) for p in PNL[net])
def arc(C, u, v, r): p = (C[0] + u[0] * r, C[1] + u[1] * r); q = (C[0] + v[0] * r, C[1] + v[1] * r); k = r * (1 - math.sqrt(.5)); return p, q, (C[0] + (u[0] + v[0]) * k, C[1] + (u[1] + v[1]) * k)
def pts(C, u, v, r): o = (C[0] + (u[0] + v[0]) * r, C[1] + (u[1] + v[1]) * r); return [(o[0] - v[0] * r * math.cos(a) - u[0] * r * math.sin(a), o[1] - v[1] * r * math.cos(a) - u[1] * r * math.sin(a)) for a in [math.pi / 2 * i / 24 for i in range(25)]]
D4 = ((1, 0), (0, 1), (-1, 0), (0, -1)); left = []
def arms(key, C, keep=True):                      # {direction: (length, where the straight copper starts, width)}
    r = {}
    for d in D4:
        e = 0; s0 = None; w = 0
        for t in NL[key]:
            if t.Type() == AT: continue
            a, c = P(t.GetStart()), P(t.GetEnd()); s = sorted((q[0] - C[0]) * d[0] + (q[1] - C[1]) * d[1] for q in (a, c))
            if max(abs((q[0] - C[0]) * d[1] - (q[1] - C[1]) * d[0]) for q in (a, c)) > .012 or s[1] < .03 or s[0] > .85: continue
            if s0 is None or s[0] < s0: s0 = s[0]; e = s[1]; w = t.GetWidth() / 1e6
        if s0 is not None and not keep: r[d] = (e, max(0, s0), w)
        elif s0 is not None:                     # the arm that ends on a pad keeps a straight piece to 0.1 mm outside it
            z = (C[0] + d[0] * e, C[1] + d[1] * e)
            for p in PNL[key[0]]:
                if p.IsOnLayer(key[1]) and p.HitTest(V(z)): q = bb(p); e -= .1 + abs(((q[0] if d[0] > 0 else q[2]) - z[0]) if d[0] else ((q[1] if d[1] > 0 else q[3]) - z[1])); break
            if e > .02: r[d] = (e, max(0, s0), w)
    return r
RR = (.8, .6, .5, .4, .3, .25, .2, .15, .1)
for key in list(NL):
    net, l = key
    if CLS.get(net) == 'LVDS': continue
    E = collections.defaultdict(list)
    for t in NL[key]:
        for q in (P(t.GetStart()), P(t.GetEnd())): E[round(q[0], 2), round(q[1], 2)].append((t, q))
    for k, L in list(E.items()):
        L = [x for x in L if x[0] in NL[key]]
        if not L or any(t.Type() == AT for t, _ in L): continue
        C = L[0][1]; A = arms(key, C, False); near0 = {d: z for d, z in A.items() if z[1] < .004}
        if len(near0) == 2 and len(L) == 2:                  # a plain turn
            (u, z1), (v, z2) = near0.items()
            if u[0] * v[0] + u[1] * v[1] or anchored(net, l, C) or abs(z1[2] - z2[2]) > .001: continue
            w = z1[2]; ok = False; far = {}
            for t, _ in L:                                     # each arm is one of the two tracks that meet here, not another one beside it
                a = P(t.GetStart()) if math.dist(P(t.GetEnd()), C) < .006 else P(t.GetEnd()); d = max((u, v), key=lambda d: (a[0] - C[0]) * d[0] + (a[1] - C[1]) * d[1]); far[d] = (a, math.dist(a, C))
            if len(far) != 2 or any(t not in (L[0][0], L[1][0]) and t.HitTest(V(C), 60000) for t in NL[key]) or any(v2.IsOnLayer(l) and v2.HitTest(V(C), 60000) for v2 in VI[net]): continue      # something else hangs on this corner
            z1, z2 = (far[u][1], 0, w), (far[v][1], 0, w)
            if w > .3: continue
            two = (L[0][0], L[1][0]); hang = 9                 # a branch that joins an arm from the side must stay on the straight part
            Q = [q for t in NL[key] if t not in two for q in (P(t.GetStart()), P(t.GetEnd()))] + [P(x.GetPosition()) for x in VI[net] if x.IsOnLayer(l)]
            for d in (u, v):
                for q in Q:
                    sl = (q[0] - C[0]) * d[0] + (q[1] - C[1]) * d[1]
                    if .003 < sl < far[d][1] - .003 and abs((q[0] - C[0]) * d[1] - (q[1] - C[1]) * d[0]) < w / 2 + .01: hang = min(hang, sl)
            for r in RR:
                if r > hang + .001: continue
                ends = [far[u][0], far[v][0]]
                if r > min(z1[0], z2[0]) - .02: continue
                if not free(net, l, pts(C, u, v, r), w, set()): continue
                for t, q in L: a = P(t.GetStart()) if math.dist(P(t.GetEnd()), C) < .006 else P(t.GetEnd()); away(t)
                for d, e in ((u, ends[0]), (v, ends[1])): put(net, l, e, (C[0] + d[0] * r, C[1] + d[1] * r), w)
                p, q, m = arc(C, u, v, r); put(net, l, p, q, w, m); ok = True; res['turn'] += 1; break
            if not ok: left.append(('turn', net.split('/')[-1], b.GetLayerName(l), C, near0))
import json, subprocess
b.Save(sys.argv[2]); js = sys.argv[2] + '.tees.json'; subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../finish/tees.py'), sys.argv[2], js], capture_output=True)
LID = {b.GetLayerName(l): l for l in LI}
for j in json.load(open(js)):
    l = LID[j['layer']]; C = (j['x'], j['y']); names = [n for (n, m) in NL if m == l and n.split('/')[-1] == j['net'] and any(t.HitTest(V(C)) or math.dist(P(t.GetPosition()), C) < 1 for t in NL[n, m])]
    if not names: continue
    net = names[0]; key = (net, l); A = arms(key, C); w = min([z[2] for z in A.values()] or [1])
    if w > .3 or len(A) < 3 or j['net'][:4] in ('SA_D', 'SB_D'): left.append(('joint', j['net'], j['layer'], C, j['corners'])); continue
    if any(z[1] > .004 for z in A.values()):                     # the branch comes in by an arc on one side: the other side gets the same
        s0 = max(z[1] for z in A.values()); rs = [s0]
    else: s0 = 0; rs = [r for r in (2.5 * w, 2 * w, 1.5 * w, .12, .08) if r <= min(z[0] for z in A.values()) - .01]
    done = 0
    for i, u in enumerate(D4):
        v = D4[(i + 1) % 4]
        if u not in A or v not in A: continue
        for r in rs:
            p, q, m = arc(C, u, v, r)
            if any(t.Type() == AT and math.dist(P(t.GetMid()), m) < .02 for t in NL[key]): break
            if A[u][0] < r - .002 or A[v][0] < r - .002: continue
            if not free(net, l, pts(C, u, v, r), w, set()): why = 'no room'; continue
            put(net, l, p, q, w, m); done += 1; break
    res['joint arcs'] += done
    if not done: left.append(('joint', j['net'], j['layer'], C, j['corners']))
off = 0
for z in list(b.Zones()):
    if z.IsTeardropArea() and any(math.dist(P(z.GetBoundingBox().GetCenter()), q) < .9 for q in MARK.get(z.GetNetname(), ())): b.Remove(z); KEEP.append(z); off += 1
b.Save(sys.argv[2]); os.remove(js)
old = open(sys.argv[1] + '.args').read() + ' ' if os.path.exists(sys.argv[1] + '.args') else ''
open(sys.argv[2] + '.args', 'w').write(old + ' '.join('--in "%s" "%s"' % (';'.join('%.2f,%.2f,%.2f,%.2f' % (x - .95, y - .95, x + .95, y + .95) for x, y in {(round(x, 2), round(y, 2)) for x, y in qs}), n.split('/')[-1]) for n, qs in MARK.items()))
print(dict(res), 'teardrops off', off); print('left', len(left)); [print('  ', *x) for x in left]
