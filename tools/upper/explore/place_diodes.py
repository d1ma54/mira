#!/usr/bin/env python3
"""place_diodes.py board.kicad_pcb [--w W] [--pitch PX PY] [--side F|B|keep] : clamp diodes of the scope inputs (D410..D425,
D510..D525) are set on free places next to their own ADC input.
Places: a grid over the zone of each half (the ADC block and the strip next to the AD9637), free = the diode outline does not
touch the outline of any other part on that side. Each diode takes the free place with the smallest
cost = distance(node pad of the diode, ADC pin) + W * distance(node pad, straight line lane end -> ADC pin),
diodes with the shortest lane-to-pin distance choose first; four rotations are tried."""
import sys, re, math, pcbnew
fn = sys.argv[1]; b = pcbnew.LoadBoard(fn); mm = pcbnew.ToMM; MM = pcbnew.FromMM
arg = lambda k, d, n=1: (type(d)(sys.argv[sys.argv.index(k) + 1]) if n == 1 else [float(x) for x in sys.argv[sys.argv.index(k) + 1:sys.argv.index(k) + 1 + n]]) if k in sys.argv else d
Wt = arg('--w', 0.5); PX, PY = arg('--pitch', [2.6, 3.2], 2); side = arg('--side', 'keep')
nets = {}
for p in b.GetPads():
    n = p.GetNetname(); m = re.search(r'Net-\(D([45])\d\d-K1', n)
    if not m: continue
    d = nets.setdefault(n, {'half': m.group(1)}); f = p.GetParentFootprint(); r = f.GetReference()
    if r in ('U401', 'U501'): d['adc'] = (mm(p.GetPosition().x), mm(p.GetPosition().y))
    elif r[0] == 'R': d['lane'] = (mm(p.GetPosition().x), 44.6)
    elif r[0] == 'D': d['fp'] = f; d['pad'] = p.GetNumber()
ZONE = {'4': (37.4, 29.0, 58.4, 44.9), '5': (115.2, 29.0, 136.2, 44.9)}      # ADC block + the strip towards the power parts
def box(f, grow=0.0):
    c = f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd).BBox()
    if c.GetWidth() == 0: c = f.GetBoundingBox(False, False)
    return (mm(c.GetLeft()) - grow, mm(c.GetTop()) - grow, mm(c.GetRight()) + grow, mm(c.GetBottom()) + grow)
hit = lambda a, c: a[0] < c[2] and a[2] > c[0] and a[1] < c[3] and a[3] > c[1]
diodes = [d['fp'] for d in nets.values() if 'fp' in d]
if side in ('F', 'B'):
    for f in diodes:
        if f.IsFlipped() != (side == 'B'): f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
home = {f.GetReference(): (f.GetPosition(), f.GetOrientationDegrees()) for f in diodes}
for f in diodes: f.SetPosition(pcbnew.VECTOR2I(MM(10 + 3 * diodes.index(f)), MM(10)))      # park outside the board while placing
def dline(p, a, c):
    L = (c[0] - a[0]) ** 2 + (c[1] - a[1]) ** 2; u = 0 if L < 1e-9 else max(0, min(1, ((p[0] - a[0]) * (c[0] - a[0]) + (p[1] - a[1]) * (c[1] - a[1])) / L))
    return math.hypot(p[0] - a[0] - u * (c[0] - a[0]), p[1] - a[1] - u * (c[1] - a[1]))
placed = 0; total = 0.0; miss = []
for n in sorted((n for n in nets if 'fp' in nets[n] and 'adc' in nets[n]), key=lambda n: math.dist(nets[n].get('lane', nets[n]['adc']), nets[n]['adc'])):
    d = nets[n]; f = d['fp']; z = ZONE[d['half']]; back = f.IsFlipped(); best = None
    others = [box(g) for g in b.GetFootprints() if g is not f and g.IsFlipped() == back and hit(box(g), (z[0] - 3, z[1] - 3, z[2] + 3, z[3] + 3))]
    rot0 = f.GetOrientationDegrees()
    nx = int((z[2] - z[0]) / (PX / 2)); ny = int((z[3] - z[1]) / (PY / 2))
    for k in range(4):
        f.SetOrientationDegrees(rot0 + 90 * k); f.SetPosition(pcbnew.VECTOR2I(0, 0)); bb = box(f, 0.05)
        pd = [p for p in f.Pads() if p.GetNumber() == d['pad']][0]; px, py = mm(pd.GetPosition().x), mm(pd.GetPosition().y)
        for i in range(nx + 1):
            for j in range(ny + 1):
                x = z[0] + i * PX / 2; y = z[1] + j * PY / 2; c = (bb[0] + x, bb[1] + y, bb[2] + x, bb[3] + y)
                if c[0] < z[0] or c[2] > z[2] or c[1] < z[1] or c[3] > z[3] or any(hit(c, o) for o in others): continue
                node = (px + x, py + y); cost = math.dist(node, d['adc']) + Wt * dline(node, d.get('lane', d['adc']), d['adc'])
                if best is None or cost < best[0]: best = (cost, x, y, k)
    if best is None: miss.append(f.GetReference()); f.SetOrientationDegrees(rot0); continue      # parked; put back below
    f.SetOrientationDegrees(rot0 + 90 * best[3]); f.SetPosition(pcbnew.VECTOR2I(MM(best[1]), MM(best[2]))); placed += 1; total += best[0]
for r in miss:
    f = b.FindFootprintByReference(r); f.SetOrientationDegrees(home[r][1]); f.SetPosition(home[r][0])
print('diodes placed %d of %d, mean cost %.1f mm, no place for %s' % (placed, len(diodes), total / max(1, placed), miss))
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn)
