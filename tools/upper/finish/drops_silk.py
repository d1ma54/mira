#!/usr/bin/env python3
"""drops_silk.py IN OUT : 1) teardrops above the channels (y < 44.72) at pads and vias, same proportions as in the channels (width 0.8, length 0.5
of the pad, curved). KiCad has no script call for them, so a channel teardrop is duplicated (that keeps its type flag) and given
a new outline; the zone filler then trims it to the clearances. 2) references of small passives leave the silkscreen (they
stay on the assembly layer); ICs, connectors, inductors keep theirs.
drops_silk.py IN OUT --nets A,B : renews the teardrops of these nets on the whole board and touches nothing else (names by their last part).
drops_silk.py IN OUT --in "x0,y0,x1,y1;..." A,B [--in ... C,D] : adds the missing teardrops of these nets inside the rectangles, the others stay."""
import sys, math, re, collections, pcbnew
mm, FM = pcbnew.ToMM, pcbnew.FromMM; Y = FM(44.72); b = pcbnew.LoadBoard(sys.argv[1]); KEEP = []
P = lambda v: (mm(v.x), mm(v.y)); V = lambda q: pcbnew.VECTOR2I(FM(q[0]), FM(q[1]))
drops = [z for z in b.Zones() if z.IsTeardropArea()]; model = next(z for z in drops if z.GetBoundingBox().GetTop() > Y)
GROUPS = [([tuple(map(float, q.split(','))) for q in sys.argv[i + 1].split(';')], set(sys.argv[i + 2].split(','))) for i, a in enumerate(sys.argv) if a == '--in']
ONLY = set(sys.argv[4].split(',')) if len(sys.argv) > 4 and sys.argv[3] == '--nets' else set() if GROUPS else None; mine = lambda n: ONLY is None or n.split('/')[-1] in ONLY
inside_area = lambda n, v: any(n.split('/')[-1] in N and any(a[0] < mm(v.x) < a[2] and a[1] < mm(v.y) < a[3] for a in A) for A, N in GROUPS)
if ONLY is not None: Y = FM(1000)
for z in drops:
    if z.GetBoundingBox().GetBottom() < Y and mine(z.GetNetname()): b.Remove(z); KEEP.append(z)
kept = collections.defaultdict(list)                       # teardrops that stay in the rectangles: no second one on top
for z in b.Zones():
    if GROUPS and z.IsTeardropArea() and any(z.GetNetname().split('/')[-1] in N for _, N in GROUPS): kept[(z.GetNetCode(), z.GetLayer())].append(z)
T = collections.defaultdict(list); pads = collections.defaultdict(list)
for t in b.GetTracks():
    if t.Type() != pcbnew.PCB_VIA_T and min(t.GetStart().y, t.GetEnd().y) < Y: T[(t.GetNetCode(), t.GetLayer())].append(t)
for p in b.GetPads(): pads[p.GetNetCode()].append(p)
CU = [l for l in b.GetEnabledLayers().CuStack()]; prio = max([40000] + [z.GetAssignedPriority() for z in b.Zones() if z.IsTeardropArea()]) if ONLY is not None else 40000; made = skipped = 0
def curve(a, c1, c2, e, n=6): return [tuple((1 - k) ** 3 * a[i] + 3 * (1 - k) ** 2 * k * c1[i] + 3 * (1 - k) * k * k * c2[i] + k ** 3 * e[i] for i in (0, 1)) for k in (j / n for j in range(n + 1))]
def drop(item, c, size, lay, inside):
    global prio, made, skipped
    for t in T.get((item.GetNetCode(), lay), ()):
        s, e = P(t.GetStart()), P(t.GetEnd()); hs, he = inside(s), inside(e)
        if hs == he: continue
        if he: s, e = e, s
        w = mm(t.GetWidth()); L = math.dist(s, e)
        if w > .9 * size or L < .1 or t.Type() != pcbnew.PCB_TRACE_T: skipped += 1; continue
        u = ((e[0] - s[0]) / L, (e[1] - s[1]) / L); lo, hi = 0, L
        for _ in range(14):
            m = (lo + hi) / 2; lo, hi = (m, hi) if inside((s[0] + u[0] * m, s[1] + u[1] * m)) else (lo, m)
        tip = min(L, hi + min(1.0, .5 * size))
        if tip - hi < .05: skipped += 1; continue
        n = (-u[1], u[0]); h = .4 * size; at = lambda d, o: (s[0] + u[0] * d + n[0] * o, s[1] + u[1] * d + n[1] * o)
        base = max(0, hi - .3 * size)
        if any(z.Outline().Contains(V(at((hi + tip) / 2, 0))) for z in kept.get((item.GetNetCode(), lay), ())): continue
        def edge(o):                                       # widest point of the pad on this side, not outside it
            while abs(o) > w / 2 and not inside(at(base, o)): o *= .9
            return o
        A, B = edge(h), edge(-h)
        if abs(A) <= w / 2 + .01 and abs(B) <= w / 2 + .01: skipped += 1; continue
        pts = curve(at(tip, w / 2), at(tip - (tip - base) * .5, w / 2), at(base + (tip - base) * .3, A * .8 if A * .8 > w / 2 else w / 2), at(base, A)) + [at(max(0, base - .02), 0)] + curve(at(base, B), at(base + (tip - base) * .3, B * .8 if B * .8 < -w / 2 else -w / 2), at(tip - (tip - base) * .5, -w / 2), at(tip, -w / 2))
        z = model.Duplicate(False).Cast()
        z.SetLayer(lay); z.SetNet(item.GetNet()); o = z.Outline(); o.RemoveAllContours(); o.NewOutline()
        for q in pts: o.Append(V(q))
        prio += 1; z.SetAssignedPriority(prio); b.Add(z); made += 1
for net, L in pads.items():
    if net <= 0: continue
    for p in L:
        if p.GetPosition().y > Y or not p.GetTeardropsEnabled() or mm(min(p.GetSizeX(), p.GetSizeY())) > 3 or not (mine(p.GetNetname()) or inside_area(p.GetNetname(), p.GetPosition())): continue
        for l in CU:
            if p.IsOnLayer(l): drop(p, P(p.GetPosition()), mm(min(p.GetSizeX(), p.GetSizeY())), l, lambda q, p=p: p.HitTest(V(q)))
nv = 0
for v in list(b.GetTracks()):
    if v.Type() != pcbnew.PCB_VIA_T or v.GetPosition().y > Y or v.GetNetCode() <= 0 or not (mine(v.GetNetname()) or inside_area(v.GetNetname(), v.GetPosition())): continue
    for l in CU:
        if not v.IsOnLayer(l) or any(p.IsOnLayer(l) and p.HitTest(v.GetPosition()) for p in pads[v.GetNetCode()]): continue
        c = P(v.GetPosition()); r = mm(v.GetWidth(l)) / 2; k = made; drop(v, c, 2 * r, l, lambda q: math.dist(q, c) < r); nv += made - k
print('teardrops made', made, 'of them at vias', nv, 'left out (arc or no room)', skipped)
if ONLY is not None: pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(sys.argv[2]); sys.exit()
n = 0
for f in b.GetFootprints():
    if re.match(r'(R|C|RN|FB|D)\d+$', f.GetReference()) and f.Reference().IsVisible() and 'Silk' in b.GetLayerName(f.Reference().GetLayer()): f.Reference().SetVisible(False); n += 1
print('references taken off the silkscreen', n)
# other references: a free place inside or round the part, 0.8 mm high; none -> assembly layer only
SIDE = {pcbnew.F_SilkS: pcbnew.F_Mask, pcbnew.B_SilkS: pcbnew.B_Mask}; busy = {l: collections.defaultdict(list) for l in SIDE}
cell = lambda q: [(i, j) for i in range(q.GetLeft() // 2000000, q.GetRight() // 2000000 + 1) for j in range(q.GetTop() // 2000000, q.GetBottom() // 2000000 + 1)]
def put(l, q):
    for k in cell(q): busy[l][k].append(q)
def box(q, m): r = pcbnew.BOX2I(q.GetPosition(), q.GetSize()); r.Inflate(FM(m)); return r
for f in b.GetFootprints():
    for l, m in SIDE.items():
        for p in f.Pads():
            if p.IsOnLayer(m): put(l, box(p.GetBoundingBox(), .2))
        for g in f.GraphicalItems():
            if g.GetLayer() == l: put(l, box(g.GetBoundingBox(), .16))
for g in b.GetDrawings():
    if g.GetLayer() in SIDE: put(g.GetLayer(), box(g.GetBoundingBox(), .16))
edge = b.GetBoardEdgesBoundingBox(); edge.Inflate(FM(-.4)); moved = hid = 0
for f in sorted(b.GetFootprints(), key=lambda f: -f.GetArea()):
    t = f.Reference(); l = t.GetLayer()
    if not t.IsVisible() or l not in SIDE: continue
    c = f.GetBoundingBox(False, False); w, h = mm(c.GetWidth()) / 2, mm(c.GetHeight()) / 2; x, y = P(c.GetCenter()); done = False; own = P(t.GetPosition())
    for z in (.8,):                  # board minimum
        t.SetTextSize(pcbnew.VECTOR2I(FM(z), FM(z))); t.SetTextThickness(FM(max(.08, z * .15))); tw = z * .5 * len(t.GetText())
        for ang in (0, 90):
            t.SetTextAngleDegrees(ang); a, d = (tw + .1, z / 2 + .1) if not ang else (z / 2 + .1, tw + .1)
            for q in [own, (x, y)] + [(x + i * (w + a), y + k) for k in (0, -h / 2, h / 2) for i in (-1, 1)] + [(x + k, y + i * (h + d)) for k in (0, -w / 2, w / 2) for i in (-1, 1)]:
                t.SetPosition(V(q)); r = t.GetBoundingBox()
                if edge.Contains(r) and not any(r.Intersects(o) for k in cell(r) for o in busy[l][k]): done = True; break
            if done: break
        if done: break
    if done: put(l, box(t.GetBoundingBox(), .16)); moved += 1
    else: t.SetVisible(False); hid += 1
print('IC and connector references placed', moved, 'no room, hidden', hid)
# a part whose footprint has no reference text on the assembly layer: its own reference goes there, so it is not lost
fab = 0
for f in b.GetFootprints():
    t = f.Reference()
    if t.IsVisible() or any(isinstance(g, pcbnew.PCB_TEXT) and 'REFERENCE' in g.GetText() for g in f.GraphicalItems()) or 'Silk' not in b.GetLayerName(t.GetLayer()): continue
    t.SetLayer(pcbnew.B_Fab if f.IsFlipped() else pcbnew.F_Fab); t.SetPosition(f.GetBoundingBox(False, False).GetCenter()); t.SetVisible(True); fab += 1
print('references moved to the assembly layer', fab)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(sys.argv[2])
