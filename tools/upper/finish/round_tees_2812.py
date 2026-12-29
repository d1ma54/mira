#!/usr/bin/env python3
"""round_tees_2812.py IN OUT LOG.json [SHRINK.json] : rounds every T-joint that tees.py reports (28.12.2026, asked by the project manager).
Each bare corner gets an arc tangent to both tracks, the same radius on both sides of the branch: 2.5 track widths, but not more than .9 of the
radius at which a hole opens between the arc and the corner, and not longer than the straight parts allow. A branch that left the track by one
wide arc to one side is straightened down to the track and gets two equal arcs. SHRINK: {"net,layer,x,y": factor} after a DRC run, 0 = leave."""
import sys, os, math, json, subprocess, collections, pcbnew
src, dst, log = sys.argv[1:4]; SH = json.load(open(sys.argv[4])) if len(sys.argv) > 4 else {}
b = pcbnew.LoadBoard(src); P = lambda v: (v.x / 1e6, v.y / 1e6); V = lambda q: pcbnew.VECTOR2I(round(q[0] * 1e6), round(q[1] * 1e6)); TR, AR = pcbnew.PCB_TRACE_T, pcbnew.PCB_ARC_T
SKIP = {'SA_DN0', 'SA_DP0', 'SB_DN7', 'SB_DP7', 'SB_SDIO'}          # fast pairs: two ends half a micron apart in one straight line, not a joint; SB_SDIO: a fork drawn below
by = collections.defaultdict(list); KEEP = []; area = collections.defaultdict(list); made = []; left = []
# ---- joints on slanting lines with a stub shorter than .1 mm in the middle: drawn by hand. (net, layer): tracks to take away, tracks to add, arcs (corner, towards, towards, radius)
HAND = [('Net-(D410-K2)', 'B.Cu', .1, [(48.655, 40.505, 48.745, 40.505)], [], [((48.65, 40.5), 0, 225, .3), ((48.75, 40.5), 0, 135, .3)]),
        ('Net-(D410-K2)', 'B.Cu', .1, [(51.105, 43.505, 51.195, 43.505)], [], [((51.1, 43.5), 0, 225, .3), ((51.2, 43.5), 0, 135, .3)]),
        ('Net-(U403A-+)', 'In6.Cu', .16, [], [], [((77.075, 46.65), 225, 90, .4), ((77.075, 46.75), 315, 90, .4)]),
        ('+2V5', 'B.Cu', .16, [], [], [((86.175, 31.9), 225, 90, .3), ((86.175, 32.0), 315, 90, .3)]),
        ('+2V5', 'In6.Cu', .16, [], [], [((89.275, 37.9), 315, 90, .3), ((89.275, 38.0), 225, 90, .3), ((89.025, 37.75), 270, 45, .3)]),
        ('GND', 'B.Cu', .1, [(46.375, 39.65, 46.425, 39.65), (45.825, 39.1, 46.375, 39.65), (46.38, 39.65, 46.4568, 39.6182)], [(45.825, 39.1, 46.4, 39.675)], [((46.4, 39.675), 225, 135, .25), ((46.4, 39.675), 225, 315, .25)]),
        ('SB_SDIO', 'F.Cu', .1, [(90.7507, 37.05, 91.225, 36.6)], [(90.863, 36.962, 91.225, 36.6)], [((90.775, 37.05), 180, 315, .3)]),
        ('LINE4', 'B.Cu', .2, [], [], [((95.525, 83.48), 180, 90, .2), ((95.625, 83.48), 0, 90, .2)]),       # the way down is .3 wide: arcs along its edges
        ('SB_CSB_N', 'B.Cu', .1, [(106.8, 49.75, 106.775, 49.7675)], [], [])]
def arc(o, C, u, v, r, w):
    phi = math.acos(max(-1, min(1, u[0] * v[0] + u[1] * v[1]))); l = r / math.tan(phi / 2); m = (u[0] + v[0], u[1] + v[1]); n = math.hypot(*m); m = (m[0] / n, m[1] / n); d = r / math.sin(phi / 2) - r
    a = pcbnew.PCB_ARC(b); a.SetStart(V((C[0] + u[0] * l, C[1] + u[1] * l))); a.SetMid(V((C[0] + m[0] * d, C[1] + m[1] * d))); a.SetEnd(V((C[0] + v[0] * l, C[1] + v[1] * l)))
    a.SetWidth(round(w * 1e6)); a.SetLayer(o.GetLayer()); a.SetNet(o.GetNet()); b.Add(a)
d45 = lambda a: (math.cos(math.radians(a)), math.sin(math.radians(a)))
for N, l, w, off, on, arcs in [] if os.environ.get('RULE') else HAND:          # RULE=1: only the joints found by tees.py (29.12.2026)
    I = [t.Cast() for t in b.GetTracks() if t.Type() != pcbnew.PCB_VIA_T and t.GetNetname().split('/')[-1] == N and b.GetLayerName(t.GetLayer()) == l]; o = I[0]
    for q in off:
        c = [t for t in I if min(max(abs(x - y) for x, y in zip(P(s) + P(e), q)) for s, e in ((t.GetStart(), t.GetEnd()), (t.GetEnd(), t.GetStart()))) < .001]
        if len(c) != 1: sys.exit(f'{N}: {len(c)} tracks at {q}')
        b.Remove(c[0]); KEEP.append(c[0])
    o = next(t for t in I if not any(t is k for k in KEEP))
    for q in on: n = pcbnew.PCB_TRACK(b); n.SetStart(V(q[:2])); n.SetEnd(V(q[2:])); n.SetWidth(round(w * 1e6)); n.SetLayer(o.GetLayer()); n.SetNet(o.GetNet()); b.Add(n)
    for C, u, v, r in arcs: arc(o, C, d45(u), d45(v), r, w); area[N].append(C); made.append((f"{N},{l},{C[0]:.3f},{C[1]:.3f}", r, w))
for z in list(b.Zones()):         # the teardrop of ball K3 stood along the old slanting track; the next step makes a new one
    if z.IsTeardropArea() and z.GetNetname().endswith('/SB_SDIO') and z.IsOnLayer(pcbnew.F_Cu) and z.Outline().Contains(V((91.05, 36.77))): b.Remove(z); KEEP.append(z)
b.Save(dst); subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tees.py'), dst, log], check=True, stderr=subprocess.DEVNULL); J = json.load(open(log))
b = pcbnew.LoadBoard(dst)
# ---- the rest by rule
for t in b.GetTracks():
    if t.Type() != pcbnew.PCB_VIA_T: by[t.GetNetname().split('/')[-1], b.GetLayerName(t.GetLayer())].append(t.Cast())
def run(L, C, u):          # how far straight copper goes from C along u, and its width
    far, w = .0, None
    for _ in range(40):
        best = far
        for t in L:
            if t.Type() != TR: continue
            a, e = P(t.GetStart()), P(t.GetEnd()); s = [(q[0] - C[0]) * u[0] + (q[1] - C[1]) * u[1] for q in (a, e)]; o = [abs((q[0] - C[0]) * u[1] - (q[1] - C[1]) * u[0]) for q in (a, e)]
            if max(o) < .004 and min(s) <= far + .003 and max(s) > best + .001:
                best = max(s)
                if w is None or min(s) < .003: w = t.GetWidth() / 1e6 if w is None else min(w, t.GetWidth() / 1e6)
        if best == far: break
        far = best
    return far, w
def hole(phi, w): s = math.sin(phi / 2); return (w / 2 + w / 2 / s) / (1 / s - 1)
for j in J:
    N, l, C = j['net'], j['layer'], (j['x'], j['y']); L = by[N, l]; k = f"{N},{l},{C[0]:.3f},{C[1]:.3f}"; f = SH.get(k, .7 if N == 'OUT' else 1)          # OUT: .2 mm to the supply pins of the line switch
    if N in SKIP or f == 0: left.append((k, 'skipped')); continue
    if j['kind'] == 'one side':
        c = [t for t in L if t.Type() == AR and abs(t.GetRadius() / 1e6 - j['len'][0]) < .02 and math.dist(P(t.GetMid()), C) < t.GetRadius() / 1e6 * .7]
        if not c: left.append((k, 'arc not found')); continue
        for t in c:
            ends = [P(t.GetStart()), P(t.GetEnd())]; dirs = [((q[0] - C[0]) / math.dist(q, C), (q[1] - C[1]) / math.dist(q, C)) for q in ends]
            back = [run(L, C, (-u[0], -u[1]))[0] for u in dirs]; i = 0 if back[0] > .05 else 1         # i: the end on the track that goes through
            if back[i] < .05 or back[1 - i] > .05: continue
            thru, stem, w = dirs[i], dirs[1 - i], t.GetWidth() / 1e6; D = [(thru, stem), ((-thru[0], -thru[1]), stem)]; R = t.GetRadius() / 1e6
            if R > hole(math.pi / 2, w) * .95:        # too wide to be mirrored without a hole: branch straight to the track, two new arcs
                n = pcbnew.PCB_TRACK(b); n.SetStart(V(ends[1 - i])); n.SetEnd(V(C)); n.SetWidth(t.GetWidth()); n.SetLayer(t.GetLayer()); n.SetNet(t.GetNet()); b.Add(n); L.append(n); b.Remove(t); KEEP.append(t); L.remove(t); old = None
            else: old = R; D = D[1:]
            break
        else: left.append((k, 'other shape')); continue
    else:
        U = [d45(a) for a in j['dirs']]; D = []; old = None
        for i, a in enumerate(j['dirs']):
            e = (j['dirs'][(i + 1) % len(U)] - a) % 360
            if any(abs(e - c) < 2 for c in j['corners']): D.append((U[i], U[(i + 1) % len(U)]))
    Q = []
    for u, v in D:
        phi = math.acos(max(-1, min(1, u[0] * v[0] + u[1] * v[1]))); (l1, w1), (l2, w2) = run(L, C, u), run(L, C, v)
        if not w1 or not w2: continue
        w = min(w1, w2); Q.append((u, v, phi, w, min((old or 2.5 * w) * f, .9 * hole(phi, w), min(l1, l2) * math.tan(phi / 2) * .98)))
    if not Q: left.append((k, 'no straight branches')); continue
    same = min(q[4] for q in Q) if len({round(q[2], 2) for q in Q}) == 1 else 0        # equal corners get equal arcs, if none of them gets too small
    for u, v, phi, w, r in Q:
        r = same if same > .6 * w else r
        if r < .6 * w: left.append((k, f'too short, r {r:.2f}')); continue
        arc(L[0], C, u, v, r, w); made.append((k, round(r, 3), w)); area[N].append(C)
for N, l, q in () if os.environ.get('RULE') else (('+3V3', 'B.Cu', (39.8, 29.4, 39.115, 29.4)), ('+5V', 'In6.Cu', (46.0, 25.7, 46.988, 25.7)), ('+15V', 'In1.Cu', (147.095, 41.15, 149.0, 41.15))):       # doubled piece that led to the wide arc
    c = [t for t in by[N, l] if t.Type() == TR and max(abs(x - y) for x, y in zip(P(t.GetStart()) + P(t.GetEnd()), q)) < .001]
    if len(c) != 1: sys.exit(f'{N}: {len(c)} tracks at {q}')
    b.Remove(c[0]); KEEP.append(c[0])
for N, l, C in (('+3V3', 'B.Cu', (123.425, 33.6)), ('+1V1', 'In6.Cu', (85.3, 34.6))):        # here the design check wants true ends where the arc lands
    I = [t.Cast() for t in b.GetTracks() if t.GetNetname().split('/')[-1] == N and b.GetLayerName(t.GetLayer()) == l]
    for a in [t for t in I if t.Type() == AR and math.dist(P(t.GetMid()), C) < .15]:
        for v in (a.GetStart(), a.GetEnd()):
            for t in [t for t in I if t.Type() == TR and t.HitTest(v) and min(math.dist(P(v), P(t.GetStart())), math.dist(P(v), P(t.GetEnd()))) > .01]:
                s, e = P(t.GetStart()), P(t.GetEnd()); q = P(v)
                if abs((e[0] - s[0]) * (q[1] - s[1]) - (e[1] - s[1]) * (q[0] - s[0])) / math.dist(s, e) > .002: continue
                n = pcbnew.PCB_TRACK(b); n.SetStart(v); n.SetEnd(t.GetEnd()); n.SetWidth(t.GetWidth()); n.SetLayer(t.GetLayer()); n.SetNet(t.GetNet()); b.Add(n); t.SetEnd(v); I.append(n)
b.Save(dst); json.dump(dict(area=area, made=made, left=left), open(log, 'w'))
print('arcs', len(made), 'joints', len({m[0] for m in made}), 'left', left)
