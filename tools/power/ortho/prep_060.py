#!/usr/bin/env python3
"""prep_060.py IN.kicad_pcb OUT_DIR [cfg_070.json …] : the task for lay.cpp when most of the card stays as it is (Power 0.6.0, 01.01.2027). Nothing is taken off: every track, via and pad on the board is an obstacle for the others.
What is laid: groups of pads of one net that no copper joins yet; for supplies the lines named in cfg_060.json; a short line with its own via for every small ground or standby pad that has none."""
import sys, os, json, math, collections, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); D = sys.argv[2]; os.makedirs(D, exist_ok=True); mm = pcbnew.ToMM; HERE = os.path.dirname(os.path.abspath(__file__)); P = lambda v: (mm(v.x), mm(v.y)); VT = pcbnew.PCB_VIA_T
F, I2, B = b.GetLayerID('F.Cu'), b.GetLayerID('In2.Cu'), b.GetLayerID('B.Cu'); LY = [F, B, I2]; nm = lambda p: p.GetParentFootprint().GetReference() + '.' + p.GetNumber(); PAD = collections.defaultdict(list); PADS = list(b.GetPads())
for p in PADS: p.GetNumber() and PAD[nm(p)].append(p)
cfg = json.load(open(HERE + '/cfg.json')); [cfg.update(json.load(open(HERE + '/' + f))) for f in ['cfg_060.json'] + sys.argv[3:]]; A3 = '+3V3_AON'; PLANE = ('GND', A3); ZN = [z for z in b.Zones() if not z.GetIsRuleArea()]; POWER = set(PLANE) | {z.GetNetname() for z in ZN}; small = lambda p: min(p.GetSizeX(), p.GetSizeY()) < 1e6
TR = list(b.GetTracks()); b.Save(D + '/bare.kicad_pcb')
# ---------------------------------------------------------------- what hangs together already (zones do not count)
IT = TR + PADS; up = list(range(len(IT))); G = collections.defaultdict(list)
def root(i):
    while up[i] != i: i = up[i]
    return i
for i, t in enumerate(IT):
    q = t.GetBoundingBox(); n = t.GetNetCode()
    if not n: continue
    for l in LY:
        if not t.IsOnLayer(l): continue
        sh = t.GetEffectiveShape(l); C = {(n, l, x, y) for x in range(q.GetLeft() // 2000000, q.GetRight() // 2000000 + 1) for y in range(q.GetTop() // 2000000, q.GetBottom() // 2000000 + 1)}
        for j in {j for c in C for j in G[c]}:
            if root(i) != root(j) and sh.Collide(IT[j].GetEffectiveShape(l), 0): up[root(i)] = root(j)
        for c in C: G[c].append(i)
own = {}; cnt = collections.Counter(root(i) for i in range(len(TR)))
for i, t in enumerate(IT[len(TR):], len(TR)): t.GetNumber() and own.setdefault(nm(t), set()).add(root(i))
bare_pad = lambda r: not any(cnt[k] for k in own[r])                      # no track touches it
same = lambda p, q: bool(own[p] & own[q])
# ---------------------------------------------------------------- the task
NX, NY = 2669, 713; X0, Y0 = 20.1, 50.0; out = ['%.3f %.3f %d %d' % (X0, Y0, NX, NY)]; W = .1; CL = .25; FINE = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName() == 'fine_pins']
nid = {}; code = lambda n: nid.setdefault(n, len(nid) + 1); err = pcbnew.FromMM(.01)
def polys(it, lay, grow=0):
    s = pcbnew.SHAPE_POLY_SET(); it.TransformShapeToPolygon(s, lay, grow, err, pcbnew.ERROR_OUTSIDE); return [[P(o.CPoint(i)) for i in range(o.PointCount())] for o in (s.Outline(k) for k in range(s.OutlineCount()))]
def ob(mask, net, ct, cv, mine, poly): out.append('ob %d %d %.3f %.3f %d %d ' % (mask, net, ct, cv, mine, len(poly)) + ' '.join('%.4f %.4f' % q for q in poly))
open_kel = [u for u in cfg['kelvin'] if bare_pad(u['pins'][0])]; kel = {}; SH = {}
# the supply of a chip comes only through the pad of its capacitor: the line from the capacitor to the pin is drawn by hand; here it counts as foreign copper, so that no other line of the supply joins it past the capacitor
def at_end(t, e): return any(math.dist(P(q), e) < .03 for q in ((t.GetPosition(),) if t.Type() == VT else (t.GetStart(), t.GetEnd())))
for c, *q in cfg.get('shield', []):
    cb = PAD[c][0]; todo = [P(PAD[z][0].GetPosition()) for z in q]; kel.update({z: code('K:fixed:' + q[0]) for z in q}); k = 0; inside = lambda p: cb.HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(p[0]), pcbnew.FromMM(p[1])))
    while todo:
        e = todo.pop()
        for t in TR:
            if t.GetNetname() != A3 or id(t) in SH or not at_end(t, e): continue
            SH[id(t)] = ('K:fixed:' + q[0], cb); k += 1; todo += [p for p in (P(t.GetStart()), P(t.GetEnd())) if not inside(p)]
    assert k, ('no line drawn from', c, q)
kel.update({r: code('K:' + u['name']) for u in open_kel for r in u['pins'] if isinstance(r, str)})
MB = {F: 1, B: 2, I2: 4}
for p in PADS:
    m = sum(MB[l] for l in LY if p.IsOnLayer(l) and (l != I2 or p.GetDrillSizeX()))
    if not m: continue
    n = kel.get(nm(p)) or code(p.GetNetname() or 'nc' + p.m_Uuid.AsString()); fine = any(z.IsOnLayer(F if m & 1 else B) and z.Outline().Contains(p.GetPosition()) for z in FINE); c = .2 if fine else .6 if nm(p).startswith('FID') else CL                                        # the camera needs a ring without copper round a fiducial
    for q in polys(p, F if m & 1 else B): ob(m, n, W + c, .3 + max(c, CL), 0, q); ob(0, n, 0, .3 + .12, 1, q)      # no via in or right at a pad
for t in TR:
    n = code(t.GetNetname())
    if id(t) in SH:                           # only what lies outside the pad of the capacitor
        w, cb = SH[id(t)]; l = t.GetLayer() if t.Type() != VT else F; s = pcbnew.SHAPE_POLY_SET(); t.TransformShapeToPolygon(s, l, 0, err, pcbnew.ERROR_OUTSIDE); c = pcbnew.SHAPE_POLY_SET(); cb.IsOnLayer(l) and cb.TransformShapeToPolygon(c, l, 0, err, pcbnew.ERROR_OUTSIDE); s.BooleanSubtract(c)
        for k in range(s.OutlineCount()): q = [P(s.Outline(k).CPoint(i)) for i in range(s.Outline(k).PointCount())]; m = 7 if t.Type() == VT else MB[l]; ob(m, code(w), W + .12, .3 + .15, 0, q); ob(m, n, W + CL, .3 + CL, 0, q)      # the supply itself may come near, everybody else keeps the full distance
        if t.Type() != VT: continue
    if t.Type() == VT: q = polys(t, F)[0]; n = code(SH[id(t)][0]) if id(t) in SH else n; ob(7, n, W + CL, .3 + CL, 0, q); ob(0, n, 0, .3 + .1, 1, q)
    else: ob(MB[t.GetLayer()], n, W + CL, .3 + CL, 0, polys(t, t.GetLayer())[0])
for n, x0, y0, x1, y1, v, *l in cfg.get('strips', []): ob(l[0] if l else 4, code(n), W + CL, v, 0, [(x0 + 20, y0 + 50.05), (x1 + 20, y0 + 50.05), (x1 + 20, y1 + 50.05), (x0 + 20, y1 + 50.05)])      # the way of a supply: nobody crosses it there (mm from the corner; v: room for vias, 0 = they may stand; last: layer, 1 front, 2 back, 4 inner = default)
for z in ZN:                                  # nobody's via inside the switching and input pours
    if z.GetNetname() in cfg['no_via'] and not z.IsOnLayer(I2): g = pcbnew.SHAPE_POLY_SET(z.Outline()); g.Inflate(pcbnew.FromMM(.35), pcbnew.CORNER_STRATEGY_CHAMFER_ALL_CORNERS, err); ob(0, code(z.GetNetname()), 0, .02, 0, [P(g.Outline(0).CPoint(i)) for i in range(g.Outline(0).PointCount())])
for p in PADS:                                # the row of vias above the slot contacts: a ground contact keeps its place free
    if nm(p).startswith('J101.') and p.GetNetname() == 'GND': x = mm(p.GetPosition().x); cfg['no_via_box'].append(['GND', x - .2, 84.3, x + .2, 85.4])
for n, x0, y0, x1, y1 in cfg['no_via_box']: ob(0, code(n), 0, .02, 0, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
def flat(q): return '%d ' % len(q) + ' '.join('%.3f %.3f' % p for p in q)
def blown(z, d=0):                            # the outline as points: an outline of a set that is gone is rubbish
    g = pcbnew.SHAPE_POLY_SET(z.Outline())
    if d: g.Inflate(pcbnew.FromMM(d), pcbnew.CORNER_STRATEGY_CHAMFER_ALL_CORNERS, err)
    return [[P(g.Outline(k).CPoint(i)) for i in range(g.Outline(k).PointCount())] for k in range(g.OutlineCount())]
for z in ZN:
    n = z.GetNetname()
    if n in PLANE and not z.IsOnLayer(I2): continue
    for l in (F, B):
        if z.IsOnLayer(l):
            hot = n in cfg['hot'] or n in cfg['switch']; out += ['area %d %d %.1f ' % (MB[l], code(n), 60 if hot else cfg['cut']) + flat(o) for o in blown(z, .32 if hot else 0)]
            if n in cfg['switch']: out += ['area %d %d 14 ' % (MB[l], code(n)) + flat(o) for o in blown(z, 1.1)]         # 1 mm from every switching node
    if z.IsOnLayer(I2) and n != A3: out += ['area 4 %d 30 ' % code(n) + flat(o) for o in blown(z)]
ed = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(ed, True); e = ed.Outline(0); E = [P(e.CPoint(i)) for i in range(e.PointCount())]
for a, c in zip(E, E[1:] + E[:1]):
    if a != c: ob(7, 9999, .3 + W, .3 + .3, 1, [a, c, (c[0] + 1e-4, c[1] + 1e-4)])
for z in [p for p in PADS if p.GetNetname() in cfg.get('wide', {})] + [t for t in TR if t.GetNetname() in cfg.get('wide', {})] + [z for z in ZN if z.GetNetname() in cfg.get('wide', {})]:      # near the switching nodes a line pays dearly: it goes there only when there is no other way
    g = pcbnew.FromMM(cfg['wide'][z.GetNetname()] + W)
    for l in (F, B):
        if not z.IsOnLayer(l): continue
        if isinstance(z, pcbnew.ZONE): s = pcbnew.SHAPE_POLY_SET(z.Outline()); s.Inflate(g, pcbnew.CORNER_STRATEGY_CHAMFER_ALL_CORNERS, err)
        else: s = pcbnew.SHAPE_POLY_SET(); z.TransformShapeToPolygon(s, l, g, err, pcbnew.ERROR_OUTSIDE)
        out += ['area %d %d 40.0 ' % (MB[l], code(z.GetNetname())) + flat([P(s.Outline(k).CPoint(i)) for i in range(s.Outline(k).PointCount())]) for k in range(s.OutlineCount())]
out.append('area 4 0 %.1f 4 20.1 50 153.5 50 153.5 90 20.1 90' % cfg.get('in2', 3)); out += ['area %d 0 %.1f 4 %s' % (a[0], a[1], ' '.join('%.2f %.2f' % q for q in ((a[2], a[3]), (a[4], a[3]), (a[4], a[5]), (a[2], a[5])))) for a in cfg['noise'] + cfg['necks'] + cfg['edge']]
units = []; out += ['noisy %d %.2f %.2f %.2f %.2f' % tuple(q) for q in cfg['noisy']]
def pin(r):
    if not isinstance(r, str): return r[0], r[1], r[2]
    p = PAD[r][0]
    if r.startswith('J101.'): return (mm(p.GetPosition().x), 85.45, 1 if p.IsOnLayer(F) else 2)
    return (*P(p.GetPosition()), sum(MB[l] for l in (F, B) if p.IsOnLayer(l)) | (4 if p.GetDrillSizeX() else 0))
def unit(name, net, kind, pins, layers=3, maxr=0):
    units.append({'name': name, 'net': net, 'kind': kind, 'pins': pins}); q = [pin(r) for r in pins]; out.append('net %d %s %d %d %.1f %d ' % (code(net), name.replace(' ', '_'), kind, layers, maxr, len(q)) + ' '.join('%.4f %.4f %d' % z for z in q))
    k = name.split('/')[-1]; out.append('class %.1f %.1f %d' % (cfg['short'].get(k, 1), 4 if any(z in k for z in cfg['quiet']) else 1, any(z in k for z in cfg['loud'])))
    for r in pins:                            # where a turn would stand too close to the pad
        if not isinstance(r, str) or r.startswith('J101.'): continue
        for p in PAD[r]:
            q = p.GetBoundingBox(); c = pin(r)
            for l, n in enumerate((F, B)):
                if p.IsOnLayer(n): out.append('nt %d %.3f %.3f %.3f %.3f %.3f %.3f' % (l, float(c[0]), float(c[1]), mm(q.GetLeft()) - .3, mm(q.GetTop()) - .3, mm(q.GetRight()) + .3, mm(q.GetBottom()) + .3))
done = set(kel)
for u in open_kel: unit('K:' + u['name'], 'K:' + u['name'], 0, u['pins'], u.get('layers', 3)); units[-1]['real'] = u['net']; units[-1]['tail'] = u.get('tail'); x, y, r = u['tail'][:3]; q = PAD[r][0].GetBoundingBox(); out.append('free %d %d %.3f %.3f %.3f %.3f' % (code(u['net']), code('K:' + u['name']), min(mm(q.GetLeft()), x) - .6, min(mm(q.GetTop()), y) - .6, max(mm(q.GetRight()), x) + .6, max(mm(q.GetBottom()), y) + .6))
for u in cfg['join']:
    s = [r for r in u[1:] if isinstance(r, str)]; done |= set(s[1:] if len(s) > 1 else ()) if u[0] in PLANE else set()
    if len(u) > 2 and len(s) == len(u) - 1 and all(same(s[0], r) for r in s[1:]): continue
    unit('J:' + '-'.join(str(r).replace(' ', '') for r in u[1:]), u[0], 0, u[1:], cfg['layers'].get('J:' + str(u[1]), 3))
for u in cfg.get('bridge', []):               # pieces of a supply that the signals of the inner layer cut off, found by bridge.py: both ends keep their own vias
    if not same(u[1], u[2]): unit('J:' + '-'.join(u[1:]), u[0], 0, u[1:], 7)
N = collections.defaultdict(list)
for r, L in PAD.items(): L[0].GetNetname() and N[L[0].GetNetname()].append(r)
for n, L in sorted(N.items()):
    k = n.split('/')[-1]
    if n in PLANE:
        for r in L:
            if r in done or r.startswith('J101') or r in cfg['no_stub'] or not small(PAD[r][0]) and [n, r] not in cfg['stub'] or not (bare_pad(r) or r in cfg.get('feed', [])) or r in cfg['own_via']: continue
            unit('S:' + r, n, 1, [r], maxr=cfg.get('far', {}).get(r, 60))
    elif n not in POWER and len(L) > 1:       # one pad of every group
        g = []
        for r in L:
            if not any(same(r, q) for q in g): g.append(r)
        g = [cfg.get('start', {}).get(r, r) for r in g]                       # a pad whose way out is laid by hand: the line goes on from its via
        if len(g) > 1: unit(k, n, 0, g, cfg['layers'].get(k, cfg.get('all_layers', 3)))
for z in ZN:                                  # where the via of a plane may stand
    if z.IsOnLayer(I2) and z.GetNetname() != A3: out += ['viaout %d ' % code(A3) + flat(o) for o in blown(z, .45)]
open(D + '/task.txt', 'w').write('\n'.join(out) + '\n'); json.dump({'units': units, 'nets': nid}, open(D + '/task.json', 'w')); c = collections.Counter(u['name'][:2] if u['name'][1] == ':' else 'net' for u in units); print('units', len(units), dict(c)); print(' '.join(u['name'] for u in units if u['name'][:2] in ('J:', 'K:')))
