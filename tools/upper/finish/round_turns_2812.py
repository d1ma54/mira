#!/usr/bin/env python3
"""round_turns_2812.py IN OUT LOG.json [SHRINK.json] : every plain 90 degree turn of two straight tracks becomes an arc (28.12.2026, asked by the project manager).
Both tracks are cut back to the arc. Radius: .5 mm or 5 track widths, the larger; not more than the straight parts give: half of a leg that turns at its
other end too, otherwise up to .9 of the way to the next pad, via or joint. Turns of one shape (net kind, width, legs, radius) form a group and get one radius.
SHRINK: {group: radius in mm} from trial DRC runs, 0 = leave."""
import sys, math, json, re, collections, pcbnew
src, dst, log = sys.argv[1:4]; b = pcbnew.LoadBoard(src); P = lambda v: (v.x / 1e6, v.y / 1e6); V = lambda q: pcbnew.VECTOR2I(round(q[0] * 1e6), round(q[1] * 1e6)); TR = pcbnew.PCB_TRACE_T
SH = {'GND|outer|0.1|1.0/3.6|0.50': .4, 'GND|outer|0.1|1.0/3.7|0.50': .4}          # .2 mm to the input resistors of the oscilloscope
if len(sys.argv) > 4: SH.update(json.load(open(sys.argv[4])))
by = collections.defaultdict(list); via = collections.defaultdict(list); pad = collections.defaultdict(list)
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T: via[t.GetNetCode()].append(t)
    else: by[t.GetNetCode(), t.GetLayer()].append(t.Cast())
for p in b.GetPads(): pad[p.GetNetCode()].append(p)
def fixed(n, l, q, r=0): v = V(q); return any(x.IsOnLayer(l) and math.dist(P(x.GetPosition()), q) < x.GetWidth(l) / 2e6 for x in via[n]) or any(x.IsOnLayer(l) and x.HitTest(v) for x in pad[n])
turns = []
for (n, l), L in by.items():
    E = collections.defaultdict(list)
    for t in L:
        for i, q in enumerate((t.GetStart(), t.GetEnd())): E[round(q.x / 2000), round(q.y / 2000)].append((t, i))
    for k, I in E.items():
        if len(I) != 2 or any(t.Type() != TR for t, _ in I): continue
        c = P(I[0][0].GetEnd() if I[0][1] else I[0][0].GetStart()); far = [P(t.GetStart() if i else t.GetEnd()) for t, i in I]; ln = [math.dist(c, f) for f in far]
        if min(ln) < .02 or abs(sum((far[0][i] - c[i]) * (far[1][i] - c[i]) for i in (0, 1))) / ln[0] / ln[1] > .03 or fixed(n, l, c): continue
        mine = {id(t) for t, _ in I}
        if any(id(t) not in mine and t.HitTest(V(c)) for t in L): continue               # a T-joint, not a turn
        turns.append(dict(n=n, l=l, c=c, I=I, far=far, ln=ln, L=L, r0=None))
at = {(t['n'], t['l'], round(t['c'][0], 2), round(t['c'][1], 2)) for t in turns}
for T in turns:
    room = []
    for (t, _), f, m in zip(T['I'], T['far'], T['ln']):
        u = ((f[0] - T['c'][0]) / m, (f[1] - T['c'][1]) / m); free = m
        for o in T['L']:                          # another track or arc that lands on this leg
            if o is t: continue
            for q in (P(o.GetStart()), P(o.GetEnd())):
                s = (q[0] - T['c'][0]) * u[0] + (q[1] - T['c'][1]) * u[1]; d = abs((q[0] - T['c'][0]) * u[1] - (q[1] - T['c'][1]) * u[0])
                if .01 < s < free and d < t.GetWidth() / 2e6: free = s
        k = 1
        while k * .02 < free and not fixed(T['n'], T['l'], (T['c'][0] + u[0] * k * .02, T['c'][1] + u[1] * k * .02)): k += 1
        hit = k * .02 < free; free = min(free, k * .02)
        turnend = (T['n'], T['l'], round(f[0], 2), round(f[1], 2)) in at and free > m - .01
        room.append(free / 2 if turnend else free * .9 if hit else free)
    w = max(t.GetWidth() for t, _ in T['I']) / 1e6; T['w'] = w; T['room'] = min(room); T['r'] = round(min(max(.5, 5 * w), T['room']) - .0005, 3)
    net = T['L'][0].GetNetname().split('/')[-1]; kind = re.sub(r'U\d+', 'U', net) if 'Net-(' in net else net; outer = T['l'] in (pcbnew.F_Cu, pcbnew.B_Cu)
    T['g'] = f"{kind}|{'outer' if outer else b.GetLayerName(T['l'])}|{w}|{'/'.join('%.1f' % x for x in sorted(T['ln']))}|{T['r']:.2f}"
KEEP = []; made = []; area = collections.defaultdict(list)          # area: pads and vias whose teardrop has to be made again (drops_silk.py --in)
low = collections.defaultdict(lambda: 9)
for T in turns: low[T['g']] = min(low[T['g']], T['r'])
for T in turns:
    r = min(low[T['g']], SH.get(T['g'], 9)); c = T['c']; rec = dict(net=T['L'][0].GetNetname().split('/')[-1], layer=b.GetLayerName(T['l']), c=c, r=r, g=T['g'], w=T['w'], made=r >= .6 * T['w']); made.append(rec)
    if not rec['made']: continue
    U = [((f[0] - c[0]) / m, (f[1] - c[1]) / m) for f, m in zip(T['far'], T['ln'])]; e = [(c[0] + u[0] * r, c[1] + u[1] * r) for u in U]; k = r * (1 - math.sqrt(.5))
    a = pcbnew.PCB_ARC(b); a.SetStart(V(e[0])); a.SetEnd(V(e[1])); a.SetMid(V((c[0] + (U[0][0] + U[1][0]) * k, c[1] + (U[0][1] + U[1][1]) * k))); t = T['I'][0][0]; a.SetWidth(min(x.GetWidth() for x, _ in T['I'])); a.SetLayer(t.GetLayer()); a.SetNet(t.GetNet()); b.Add(a)
    for (t, i), q in zip(T['I'], e): t.SetEnd(V(q)) if i else t.SetStart(V(q))
for (n, l), L in by.items():
    for t in L:
        if t.Type() == TR and t.GetLength() < 2000: b.Remove(t); KEEP.append(t)       # legs eaten by the arcs at both ends
def off(n, l, q):          # how far q is from the middle line of the nearest track of the net
    best = 9
    for t in by[n, l]:
        if any(t is k for k in KEEP): continue
        if t.Type() == TR:
            p, e = P(t.GetStart()), P(t.GetEnd()); m = math.dist(p, e); k = max(0, min(1, ((q[0] - p[0]) * (e[0] - p[0]) + (q[1] - p[1]) * (e[1] - p[1])) / m / m)) if m else 0; best = min(best, math.dist(q, (p[0] + k * (e[0] - p[0]), p[1] + k * (e[1] - p[1]))))
    return best
stale = 0; near = collections.defaultdict(list)
for T in turns: near[T['n'], T['l']].append(T['c'])
for z in list(b.Zones()):          # a teardrop whose tip stood on the part that was cut away would stick out beside the arc
    if not z.IsTeardropArea(): continue
    n, l = z.GetNetCode(), z.GetLayer(); o = z.Outline().Outline(0); q = [P(o.CPoint(i)) for i in range(o.PointCount())]; m = (sum(x for x, _ in q) / len(q), sum(y for _, y in q) / len(q))
    if not any(math.dist(m, c) < 2 for c in near[n, l]): continue
    it = min([x for x in via[n] + pad[n] if x.IsOnLayer(l)], key=lambda x: math.dist(P(x.GetPosition()), m)); c = P(it.GetPosition()); f = sorted(q, key=lambda v: -math.dist(v, c)); g = next(v for v in f if math.dist(v, f[0]) > .05)
    if off(n, l, ((f[0][0] + g[0]) / 2, (f[0][1] + g[1]) / 2)) > .015: b.Remove(z); KEEP.append(z); stale += 1; area[z.GetNetname().split('/')[-1]].append(c)
print('teardrops to make again', stale)
b.Save(dst); json.dump(dict(area=area, made=made), open(log, 'w'))
print('turns', len(made), 'arcs', sum(m['made'] for m in made), 'groups', len(low), 'radii', sorted(collections.Counter(round(m['r'], 2) for m in made).items()), 'left', [(m['net'], m['layer'], [round(x, 3) for x in m['c']], m['r']) for m in made if not m['made']])
