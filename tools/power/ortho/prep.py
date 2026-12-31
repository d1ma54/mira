#!/usr/bin/env python3
"""prep.py IN.kicad_pcb OUT_DIR : takes the thin tracks off the Power card and writes the task for lay.cpp (31.12.2026).
What stays: tracks wider than 0.3 mm with their vias, power zones, vias inside pads and power zones. Everything else is laid again."""
import sys, os, json, math, collections, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); D = sys.argv[2]; os.makedirs(D, exist_ok=True); mm = pcbnew.ToMM; KEEP = []
P = lambda v: (mm(v.x), mm(v.y)); VT = pcbnew.PCB_VIA_T; F, I2, B = b.GetLayerID('F.Cu'), b.GetLayerID('In2.Cu'), b.GetLayerID('B.Cu'); LY = [F, B, I2]
nm = lambda p: p.GetParentFootprint().GetReference() + '.' + p.GetNumber(); PAD = collections.defaultdict(list)
PADS = list(b.GetPads())
for p in PADS: PAD[nm(p)].append(p)
PLANE = ('GND', '+3V3_AON'); A3 = '+3V3_AON'; cfg = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cfg.json')))
POWER = set(PLANE) | set(cfg['power']); thin = [t for t in b.GetTracks() if t.Type() != VT and t.GetWidth() < 300000]; wide = [t for t in b.GetTracks() if t.Type() != VT and t.GetWidth() >= 300000]; vias = [t for t in b.GetTracks() if t.Type() == VT]
small = lambda p: min(p.GetSizeX(), p.GetSizeY()) < 1e6; key = lambda v: (v.x, v.y)
wend = {key(q) for t in wide for q in (t.GetStart(), t.GetEnd())}; ZN = [z for z in b.Zones() if not z.GetIsRuleArea()]
def on_wide(v): return any(t.HitTest(v.GetPosition(), 0) for t in wide if t.GetNetCode() == v.GetNetCode())
def in_pad(v): return any(p.GetNetCode() == v.GetNetCode() and p.HitTest(v.GetPosition()) for p in b.GetPads())
stay = []; gone = list(thin); fixed_groups = set(cfg['keep_clusters'])
# clusters named in the config keep their thin tracks (pins of a chip to its own thermal pad)
kp = [p for n in fixed_groups for p in PAD[n]]
def keepthin(t): return any(p.GetNetCode() == t.GetNetCode() and p.IsOnLayer(t.GetLayer()) and (p.HitTest(t.GetStart()) or p.HitTest(t.GetEnd())) for p in kp) and t.Type() == pcbnew.PCB_TRACE_T and (abs(t.GetStart().x - t.GetEnd().x) < 2000 or abs(t.GetStart().y - t.GetEnd().y) < 2000)
keep = [t for t in thin if keepthin(t)]; gone = [t for t in thin if t not in keep]
big = [p for p in b.GetPads() if p.GetNetname() == 'GND' and not small(p) and not nm(p).startswith('J101')]
for v in vias:
    n = v.GetNetname(); q = v.GetPosition(); touched = any(t.HitTest(q, 0) for t in gone if t.GetNetCode() == v.GetNetCode())
    if in_pad(v) or on_wide(v) or any(t.HitTest(q, 0) for t in keep if t.GetNetCode() == v.GetNetCode()): stay.append(v); continue
    if n in POWER and n not in PLANE and any(z.GetNetname() == n and (z.IsOnLayer(F) or z.IsOnLayer(B)) and z.Outline().Contains(q) for z in ZN): stay.append(v); continue
    if n in PLANE and not touched and any(p.GetBoundingBox().GetInflated(pcbnew.FromMM(1.2)).Contains(q) for p in big): stay.append(v); continue
    if n in PLANE and touched and any(p.GetBoundingBox().GetInflated(pcbnew.FromMM(1.0)).Contains(q) for p in big) and not any(p.HitTest(t.GetStart()) or p.HitTest(t.GetEnd()) for t in gone if t.GetNetCode() == v.GetNetCode() and t.HitTest(q, 0) for p in b.GetPads() if p.GetNetname() == n and small(p)): stay.append(v); continue
    gone.append(v)
print('tracks off', len([t for t in gone if t.Type() != VT]), 'vias off', len([t for t in gone if t.Type() == VT]), 'vias stay', len(stay), 'thin kept', len(keep))
for v in [v for v in gone if v.Type() == VT and any(math.dist(P(v.GetPosition()), q) < .05 for q in cfg['keep_via'])]: gone.remove(v); stay.append(v)
for v in [v for v in stay if any(math.dist(P(v.GetPosition()), q) < .05 for q in cfg['drop_via'])]: stay.remove(v); gone.append(v)
for t in gone: b.Remove(t); KEEP.append(t)
for p in PADS:                                # the 24 V contacts: the same wide straight strip as at every other supply contact
    if nm(p).startswith('J101') and p.GetNetname() == 'Net-(D101-A1)' and p.IsOnLayer(F):
        x = p.GetPosition().x; t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(x, 87750000)); t.SetEnd(pcbnew.VECTOR2I(x, 83700000)); t.SetWidth(480000); t.SetLayer(F); t.SetNet(p.GetNet()); b.Add(t); wide.append(t)
for r, (x, y, a) in cfg.get('move', {}).items(): f = b.FindFootprintByReference(r); f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))); f.SetOrientationDegrees(a)
b.Save(D + '/bare.kicad_pcb')
# the task
NX, NY = 2669, 713; X0, Y0 = 20.1, 50.0; out = ['%.3f %.3f %d %d' % (X0, Y0, NX, NY)]; W = .1; CL = .25; FINE = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName() == 'fine_pins']
nid = {}; code = lambda n: nid.setdefault(n, len(nid) + 1); err = pcbnew.FromMM(.01)
def polys(it, lay, grow=0):
    s = pcbnew.SHAPE_POLY_SET(); it.TransformShapeToPolygon(s, lay, grow, err, pcbnew.ERROR_OUTSIDE); return [[P(o.CPoint(i)) for i in range(o.PointCount())] for o in (s.Outline(k) for k in range(s.OutlineCount()))]
def ob(mask, net, ct, cv, own, poly): out.append('ob %d %d %.3f %.3f %d %d ' % (mask, net, ct, cv, own, len(poly)) + ' '.join('%.4f %.4f' % q for q in poly))
kel = {}                                    # pads that belong to a measuring line: their own net id
for i, u in enumerate(cfg['kelvin']):
    for r in u['pins']:
        if isinstance(r, str): kel[r] = code('K:' + u['name'])
MB = {F: 1, B: 2, I2: 4}
for p in b.GetPads():
    m = sum(MB[l] for l in LY if p.IsOnLayer(l) and (l != I2 or p.GetDrillSizeX()))
    if not m: continue
    n = kel.get(nm(p)) or code(p.GetNetname() or 'nc' + p.m_Uuid.AsString()); fine = any(z.IsOnLayer(F if m & 1 else B) and z.Outline().Contains(p.GetPosition()) for z in FINE); c = .2 if fine else CL
    for q in polys(p, F if m & 1 else B): ob(m, n, W + c, .3 + CL, 0, q); ob(0, n, 0, .3 + .12, 1, q)      # no via in or right at a pad
for t in stay + wide + keep:
    n = code(t.GetNetname())
    if t.Type() == VT:
        q = polys(t, F)[0]; ob(7, n, W + CL, .3 + CL, 0, q); ob(0, n, 0, .3 + .1, 1, q)
    else: ob(MB[t.GetLayer()], n, W + CL, .3 + CL, 0, polys(t, t.GetLayer())[0])
for z in ZN:                                  # nobody's via inside the switching and input pours
    if z.GetNetname() in cfg['no_via'] and not z.IsOnLayer(I2):
        g = pcbnew.SHAPE_POLY_SET(z.Outline()); g.Inflate(pcbnew.FromMM(.35), pcbnew.CORNER_STRATEGY_CHAMFER_ALL_CORNERS, err); ob(0, code(z.GetNetname()), 0, .02, 0, [P(g.Outline(0).CPoint(i)) for i in range(g.Outline(0).PointCount())])
for p in PADS:                                # the row of vias above the slot contacts: a ground contact keeps its place free
    if nm(p).startswith('J101.') and p.GetNetname() == 'GND': x = mm(p.GetPosition().x); cfg['no_via_box'].append(['GND', x - .2, 84.3, x + .2, 85.4])
for n, x0, y0, x1, y1 in cfg['no_via_box']: ob(0, code(n), 0, .02, 0, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
kn = {u['net'] for u in cfg['kelvin']}
for z in ZN:
    n = z.GetNetname()
    if n in ('GND', '+3V3_AON') and not z.IsOnLayer(I2): continue
    o = z.Outline().Outline(0); poly = [P(o.CPoint(i)) for i in range(o.PointCount())]
    for l in (F, B):
        if z.IsOnLayer(l):
            if n in cfg['hot']: g = pcbnew.SHAPE_POLY_SET(z.Outline()); g.Inflate(pcbnew.FromMM(.32), pcbnew.CORNER_STRATEGY_CHAMFER_ALL_CORNERS, err); poly = [P(g.Outline(0).CPoint(i)) for i in range(g.Outline(0).PointCount())]
            out.append('area %d %d %.1f %d ' % (MB[l], code(n), 60 if n in cfg['hot'] else cfg['cut'], len(poly)) + ' '.join('%.3f %.3f' % q for q in poly))
    if z.IsOnLayer(I2) and n != '+3V3_AON': out.append('area 4 %d 30 %d ' % (code(n), len(poly)) + ' '.join('%.3f %.3f' % q for q in poly))
for l, poly in (((1, 2), None),): pass
o = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(o, True); e = o.Outline(0); E = [P(e.CPoint(i)) for i in range(e.PointCount())]
for a, c in zip(E, E[1:] + E[:1]):
    if a != c: ob(7, 9999, .3 + W, .3 + .3, 1, [a, c, (c[0] + 1e-4, c[1] + 1e-4)])
out.append('area 4 0 %.1f 4 20.1 50 153.5 50 153.5 90 20.1 90' % cfg.get('in2', 3))
for a in cfg['noise'] + cfg['necks']: out.append('area %d 0 %.1f 4 %s' % (a[0], a[1], ' '.join('%.2f %.2f' % q for q in ((a[2], a[3]), (a[4], a[3]), (a[4], a[5]), (a[2], a[5])))))
units = []; out += ['noisy %d %.2f %.2f %.2f %.2f' % tuple(q) for q in cfg['noisy']]
def pin(r, k=0):
    if not isinstance(r, str): return r[0], r[1], r[2]
    p = PAD[r][k]
    if r.startswith('J101.'): return (mm(p.GetPosition().x), 85.45, 1 if p.IsOnLayer(F) else 2)
    return (*P(p.GetPosition()), sum(MB[l] for l in (F, B) if p.IsOnLayer(l)) | (4 if p.GetDrillSizeX() else 0))
def unit(name, net, kind, pins, layers=3, maxr=0): units.append({'name': name, 'net': net, 'kind': kind, 'pins': pins}); q = [pin(r) for r in pins]; out.append('net %d %s %d %d %.1f %d ' % (code(net), name.replace(' ', '_'), kind, layers, maxr, len(q)) + ' '.join('%.4f %.4f %d' % z for z in q))
_unit = unit
def unit(name, net, kind, pins, layers=3, maxr=0):
    _unit(name, net, kind, pins, layers, maxr)
    k = name.split('/')[-1]; loud = any(z in k for z in cfg['loud']); out.append('class %.1f %.1f %d' % (cfg['short'].get(k, 1), 4 if any(z in k for z in cfg['quiet']) else 1, loud))
    for r in pins:                              # where a turn would stand too close to the pad
        if not isinstance(r, str) or r.startswith('J101.'): continue
        for p in PAD[r]:
            q = p.GetBoundingBox(); c = pin(r)
            for l, n in enumerate(('F.Cu', 'B.Cu')):
                if p.IsOnLayer(b.GetLayerID(n)): out.append('nt %d %.3f %.3f %.3f %.3f %.3f %.3f' % (l, float(c[0]), float(c[1]), mm(q.GetLeft()) - .3, mm(q.GetTop()) - .3, mm(q.GetRight()) + .3, mm(q.GetBottom()) + .3))
for u in cfg['kelvin']: unit('K:' + u['name'], 'K:' + u['name'], 0, u['pins'], u.get('layers', 3)); units[-1]['real'] = u['net']; units[-1]['tail'] = u.get('tail'); x, y, r = u['tail'][:3]; q = PAD[r][0].GetBoundingBox(); out.append('free %d %d %.3f %.3f %.3f %.3f' % (code(u['net']), code('K:' + u['name']), min(mm(q.GetLeft()), x) - .6, min(mm(q.GetTop()), y) - .6, max(mm(q.GetRight()), x) + .6, max(mm(q.GetBottom()), y) + .6))
for u in cfg['join']: unit('J:' + '-'.join(map(str, u[1:])), u[0], 0, u[1:])
done = {r for u in cfg['join'] for r in u[2:] if isinstance(r, str)} | set(kel) | fixed_groups | set(cfg['no_stub'])
N = collections.defaultdict(list)
for r, L in PAD.items(): N[L[0].GetNetname()].append(r)
for n, L in N.items():
    if n in PLANE:
        for r in L:
            if r in done or r.startswith('J101') or not small(PAD[r][0]) or r in cfg['own_via']: continue
            unit('S:' + r, n, 1, [r], maxr=60)
    elif n not in POWER and n and len(L) > 1: unit(n.split('/')[-1], n, 0, L, cfg['layers'].get(n.split('/')[-1], cfg.get('all_layers', 3)))
for n, r in cfg['stub']: unit('S:' + r, n, 1, [r], maxr=60)
for z in ZN:                                  # where the via of a plane may stand
    if not z.IsOnLayer(I2): continue
    n = z.GetNetname(); s = pcbnew.SHAPE_POLY_SET(z.Outline()); main = n == '+3V3_AON'
    if main: continue
    for net, g, w in ((A3, .45, 'viaout'), (n, -.45, 'viain')):
        if w == 'viain' and n not in {q[0] for q in cfg['stub']}: continue
        q = pcbnew.SHAPE_POLY_SET(s); q.Inflate(pcbnew.FromMM(g), pcbnew.CORNER_STRATEGY_CHAMFER_ALL_CORNERS, err)
        for k in range(q.OutlineCount()): o = q.Outline(k); out.append('%s %d %d ' % (w, code(net), o.PointCount()) + ' '.join('%.3f %.3f' % P(o.CPoint(i)) for i in range(o.PointCount())))
open(D + '/task.txt', 'w').write('\n'.join(out) + '\n'); json.dump({'units': units, 'nets': nid}, open(D + '/task.json', 'w')); print('units', len(units), collections.Counter(u['kind'] for u in units))
