#!/usr/bin/env python3
"""apply.py IN.kicad_pcb DUMP.txt RESULT.txt OUT.kicad_pcb : puts the courses of ortho.cpp on the board. Corners get arcs, as large as the neighbours allow (0.8 mm at most)."""
import sys, math, json, collections, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); J = json.load(open(sys.argv[2] + '.json')); U = J['units']; R = [l.split() for l in open(sys.argv[3])]; LN = ['F.Cu', 'In1.Cu', 'In4.Cu', 'In6.Cu', 'B.Cu']; LI = [b.GetLayerID(l) for l in LN]; KEEP = []
ID = {t.m_Uuid.AsString(): t for t in b.GetTracks()}; ch = {int(r[0]) for r in R if r[1] == '1' or '--all' in sys.argv}; path = {int(r[0]): [(int(r[3 + 3 * i]), float(r[4 + 3 * i]), float(r[5 + 3 * i])) for i in range(int(r[2]))] for r in R}
own = collections.defaultdict(set)
for i, u in enumerate(U):
    for t in u['ids']: own[t].add(i)
grow = True                                    # a track shared with a unit that stays: that unit is drawn again as it was
while True:
    g_ = {t for i in ch for t in U[i]['ids']}; m_ = {j for t in g_ for j in own[t]} - ch
    if not m_: break
    ch |= m_
redo = set(ch); gone = {t for i in ch for t in U[i]['ids']}; again = {j for t in gone for j in own[t]} - ch
for i in again: gone |= {t for t in U[i]['ids'] if ID[t].Type() != pcbnew.PCB_VIA_T and own[t] & ch}
fil = {t for i in ch for t in U[i]['fillets']}; MARK = collections.defaultdict(list); P = lambda v: (v.x / 1e6, v.y / 1e6); V = lambda q: pcbnew.VECTOR2I(round(q[0] * 1e6), round(q[1] * 1e6))
oldgeo = {}
for t in gone | fil:
    o = ID[t]; oldgeo[t] = (o.Type(), o.GetLayer(), P(o.GetStart()), P(o.GetEnd()), P(o.GetMid()) if o.Type() == pcbnew.PCB_ARC_T else None, o.GetWidth()); MARK[o.GetNetname()] += [P(o.GetStart()), P(o.GetEnd())]
part = []                                      # pieces of shared tracks that a staying unit still needs
for i in again:
    p = path[i]
    for a, c in zip(p, p[1:]):
        if a[0] == c[0] and math.dist(a[1:], c[1:]) > 5e-4:
            m = ((a[1] + c[1]) / 2, (a[2] + c[2]) / 2)
            for t in U[i]['ids']:
                if t in gone and ID[t].Type() == pcbnew.PCB_TRACE_T and ID[t].GetLayer() == LI[a[0]] and ID[t].HitTest(V(m), 0) and all(ID[t].HitTest(V(q[1:]), 2000) for q in (a, c)): part.append((U[i]['net'], a[0], a[1:], c[1:], ID[t].GetWidth())); break
arcs_back = [t for i in again for t in U[i]['ids'] if t in gone and ID[t].Type() == pcbnew.PCB_ARC_T]; gone -= set(arcs_back)
G = collections.defaultdict(set); CELL = 1.0; IT = {}; SH = {}; n = 0
def cells(x0, y0, x1, y1): return [(i, j) for i in range(int(x0 // CELL), int(x1 // CELL) + 1) for j in range(int(y0 // CELL), int(y1 // CELL) + 1)]
def put(key, sh, lay, net, bb, flags):
    IT[key] = (sh, lay, net, flags, bb)
    for c in cells(*bb): G[c].add(key)
def drop(key):
    for c in cells(*IT[key][4]): G[c].discard(key)
    del IT[key]
CLS = {str(k): str(v.GetNetClassName()) for k, v in b.GetNetInfo().NetsByName().items()}
crt = lambda r: b.FindFootprintByReference(r).GetCourtyard(b.FindFootprintByReference(r).GetLayer() == pcbnew.F_Cu and pcbnew.F_CrtYd or pcbnew.B_CrtYd).BBox()
u2 = crt('U201'); UB = (u2.GetLeft() / 1e6, u2.GetTop() / 1e6, u2.GetRight() / 1e6, u2.GetBottom() / 1e6); inU = lambda bb: bb[2] > UB[0] and bb[0] < UB[2] and bb[3] > UB[1] and bb[1] < UB[3]
for o in list(b.GetTracks()) + list(b.GetPads()):
    if o.m_Uuid.AsString() in gone | fil: continue
    q = o.GetBoundingBox(); bb = (q.GetLeft() / 1e6, q.GetTop() / 1e6, q.GetRight() / 1e6, q.GetBottom() / 1e6)
    for l in LI:
        if o.IsOnLayer(l): put((o.m_Uuid.AsString(), l), o.GetEffectiveShape(l), l, o.GetNetname(), bb, (inU(bb), o.Type() == pcbnew.PCB_VIA_T, o.Type() == pcbnew.PCB_PAD_T))
def need(net, k): c, d = CLS.get(net, ''), CLS.get(k[2], ''); return .5 if 'LowCurrent' in d else .28 if ('DAC_Bus' in c or 'DAC_Bus' in d) and not k[3][1] and not k[3][2] else .2
def free(net, l, pts, w):
    sh = pcbnew.SHAPE_LINE_CHAIN(); [sh.Append(V(p)) for p in pts]; bb = (min(p[0] for p in pts) - w / 2, min(p[1] for p in pts) - w / 2, max(p[0] for p in pts) + w / 2, max(p[1] for p in pts) + w / 2); me = inU(bb); ks = {k for c in cells(bb[0] - .5, bb[1] - .5, bb[2] + .5, bb[3] + .5) for k in G[c]}
    for k in ks:
        q = IT[k]
        if q[1] != l or q[2] == net: continue
        n = (.155 if q[3][1] else .1) if me and q[3][0] else need(net, q)
        if q[0].Collide(sh, round((n + w / 2) * 1e6) - 900): return False
    return True
# courses as lists per layer, corners with radius index
RAD = [.05, .1, .15, .2, .25, .3, .4, .5, .6, .8]; W = []
for i in sorted(ch):
    p = path[i]; run = [p[0]]; S = []
    for a, c in zip(p, p[1:]):
        if a[0] != c[0]: S.append(run); W.append((i, 'via', a, c)); run = [c]
        else: run.append(c)
    S.append(run)
    for r in S:
        if len(r) > 1: W.append([i, r[0][0], [q[1:] for q in r], [0] * len(r)])
def fillet(a, c, d, r):
    u = [(a[k] - c[k]) / math.dist(a, c) for k in (0, 1)]; v = [(d[k] - c[k]) / math.dist(d, c) for k in (0, 1)]; th = math.acos(max(-1, min(1, u[0] * v[0] + u[1] * v[1]))); s = r / math.tan(th / 2); h = [u[k] + v[k] for k in (0, 1)]; z = math.hypot(*h) or 1; D = r / math.sin(th / 2)
    return [tuple(c[k] + q[k] * s for k in (0, 1)) for q in (u, v)] + [tuple(c[k] + h[k] / z * (D - r) for k in (0, 1))], s, tuple(c[k] + h[k] / z * D for k in (0, 1))
def shape(pts, rr):
    out = [pts[0]]
    for k in range(1, len(pts) - 1):
        if rr[k]:
            (p, q, m), s, o = fillet(pts[k - 1], pts[k], pts[k + 1], RAD[rr[k]]); r = RAD[rr[k]]; A = math.atan2(p[1] - o[1], p[0] - o[0]); Z = math.atan2(q[1] - o[1], q[0] - o[0]); d = (Z - A + math.pi) % (2 * math.pi) - math.pi; out += [(o[0] + r * math.cos(A + d * z / 6), o[1] + r * math.sin(A + d * z / 6)) for z in range(7)]
        else: out.append(pts[k])
    return out + [pts[-1]]
def padlen(net, l, q, to):                      # straight piece that the first leg keeps: to 0.1 mm outside the pad
    for p in PAD[net]:
        if p.IsOnLayer(LI[l]) and p.HitTest(V(q)):
            bb = p.GetBoundingBox(); d = (to[0] - q[0], to[1] - q[1]); e = (bb.GetRight() / 1e6 - q[0] if d[0] > .001 else q[0] - bb.GetLeft() / 1e6) if abs(d[0]) > abs(d[1]) else (bb.GetBottom() / 1e6 - q[1] if d[1] > 0 else q[1] - bb.GetTop() / 1e6); return e + .1
    return .13
PAD = collections.defaultdict(list)
for p in b.GetPads(): PAD[p.GetNetname()].append(p)
def reg(k):
    i, l, pts, rr = W[k]; q = shape(pts, rr); w = U[i]['w']; sh = pcbnew.SHAPE_COMPOUND() if False else None
    c = pcbnew.SHAPE_LINE_CHAIN(); [c.Append(V(z)) for z in q]; SH[k] = c; bb = (min(z[0] for z in q) - w / 2, min(z[1] for z in q) - w / 2, max(z[0] for z in q) + w / 2, max(z[1] for z in q) + w / 2)
    for a, d in enumerate(zip(q, q[1:])):
        s = pcbnew.SHAPE_SEGMENT(V(d[0]), V(d[1]), round(w * 1e6)); e = (min(d[0][0], d[1][0]) - w / 2, min(d[0][1], d[1][1]) - w / 2, max(d[0][0], d[1][0]) + w / 2, max(d[0][1], d[1][1]) + w / 2); put((k, a), s, LI[l], U[i]['net'], e, (inU(e), False, False)); W[k].append((k, a)) if len(W[k]) > 4 or True else None
def unreg(k):
    for key in W[k][4:]: drop(key)
    del W[k][4:]
T = [k for k, z in enumerate(W) if z[1] != 'via']
for z in W:
    if z[1] == 'via':                          # the new vias stand in the way of arcs too
        m = sorted((z[2][0], z[3][0])); mi = m in ([0, 1], [3, 4]); r = .125 if mi else .2; x, y = z[2][1:]
        for l in (m if mi else range(5)): bb = (x - r, y - r, x + r, y + r); put(('v', x, y, l), pcbnew.SHAPE_SEGMENT(V((x, y)), V((x + 1e-5, y)), round(2 * r * 1e6)), LI[l], U[z[0]]['net'], bb, (inU(bb), True, False))
for k in T: reg(k)
left = {(k, c) for k in T for c in range(1, len(W[k][2]) - 1)}
for _ in range(4):
    for step in range(1, len(RAD)):
        for k, c in sorted(left):
            i, l, pts, rr = W[k][:4]
            if rr[c] != step - 1: continue
            r = RAD[step]; a, d, e = pts[c - 1:c + 2]; an = math.pi - math.acos(max(-1, min(1, ((a[0] - d[0]) * (e[0] - d[0]) + (a[1] - d[1]) * (e[1] - d[1])) / math.dist(a, d) / math.dist(d, e)))); s = r * math.tan(an / 2)
            def spare(x, y, o): L = math.dist(pts[x], pts[y]); return L - (padlen(U[i]['net'], l, pts[o], pts[c]) if o in (0, len(pts) - 1) else max(L / 2 if rr[o] < step and o not in (0, len(pts) - 1) else 0, 0) or RAD[rr[o]] * (math.tan((math.pi - math.acos(max(-1, min(1, ((pts[o - 1][0] - pts[o][0]) * (pts[o + 1][0] - pts[o][0]) + (pts[o - 1][1] - pts[o][1]) * (pts[o + 1][1] - pts[o][1])) / math.dist(pts[o - 1], pts[o]) / math.dist(pts[o], pts[o + 1]))))) / 2) if rr[o] else 0))
            if s > spare(c - 1, c, c - 1) + 1e-6 or s > spare(c, c + 1, c + 1) + 1e-6: continue
            q = shape([a, d, e], [0, step, 0])[1:-1]
            if free(U[i]['net'], LI[l], q, U[i]['w']): unreg(k); rr[c] = step; reg(k)
rad = collections.Counter()
for t in gone | fil: o = ID[t]; b.Remove(o); KEEP.append(o)
def track(net, l, a, c, w, mid=None):
    o = pcbnew.PCB_ARC(b) if mid else pcbnew.PCB_TRACK(b); o.SetStart(V(a)); o.SetEnd(V(c)); mid and o.SetMid(V(mid)); o.SetWidth(w); o.SetLayer(LI[l]); o.SetNet(b.FindNet(net)); b.Add(o); MARK[net] += [a, c]
for net, l, a, c, w in part: track(net, l, a, c, w)
for z in W:
    i = z[0]; net = U[i]['net']
    if z[1] == 'via':
        a, c = z[2], z[3]; m = {a[0], c[0]}; v = pcbnew.PCB_VIA(b); v.SetPosition(V(a[1:])); v.SetNet(b.FindNet(net))
        if m in ({0, 1}, {3, 4}): v.SetViaType(pcbnew.VIATYPE_MICROVIA); v.SetLayerPair(LI[min(m)], LI[max(m)]); v.SetDrill(100000); v.SetWidth(250000)
        else: v.SetDrill(300000); v.SetWidth(400000)
        b.Add(v); MARK[net].append(a[1:]); continue
    l, pts, rr = z[1:4]; w = round(U[i]['w'] * 1e6); last = pts[0]
    for c in range(1, len(pts)):
        if c == len(pts) - 1 or not rr[c]:
            if c < len(pts) - 1: rad['sharp'] += 1
            if math.dist(last, pts[c]) > 5e-4: track(net, l, last, pts[c], w)
            last = pts[c]; continue
        (p, q, m), s, o = fillet(pts[c - 1], pts[c], pts[c + 1], RAD[rr[c]]); rad[RAD[rr[c]]] += 1
        if math.dist(last, p) > 5e-4: track(net, l, last, p, w)
        track(net, l, p, q, w, m); last = q
off = 0
for z in list(b.Zones()):
    if z.IsTeardropArea():
        c = P(z.GetBoundingBox().GetCenter())
        if any(math.dist(c, q) < .9 for q in MARK.get(z.GetNetname(), ())): b.Remove(z); KEEP.append(z); off += 1
b.Save(sys.argv[4]); open(sys.argv[4] + '.args', 'w').write(' '.join('--in "%s" "%s"' % (';'.join('%.2f,%.2f,%.2f,%.2f' % (x - .95, y - .95, x + .95, y + .95) for x, y in {(round(x, 2), round(y, 2)) for x, y in qs}), n.split('/')[-1]) for n, qs in MARK.items()))
print('units laid again', len(ch), 'drawn again as they were', len(again), 'corners by radius', dict(sorted(rad.items(), key=str)), 'teardrops off', off)
