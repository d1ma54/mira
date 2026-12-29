#!/usr/bin/env python3
"""buck_2912.py IN OUT : the 5 V -> 1.1 V and 1.8 V converters U101 / U102 laid out as their data sheet asks (29.12.2026, asked by the project manager).
Before: SW ran 8 mm round the chip and past the feedback divider (0.20 mm), the input capacitors were 4.7 and 7.1 mm away from pin 4.
After: the chip is turned so that SW (pin 3) looks straight at its inductor; +5 V comes down one line through R110, C120 (10 uF), C121 (100 nF) into pin 4;
the ground of C121 goes under the chip to pin 2; the divider stands on the other side, at pin 5, its FB node only on the bottom layer. The inductors and all outputs stay.
Teardrops afterwards: drops_silk.py IN OUT --in RECTANGLES NETS (this script writes them to OUT.args)."""
import sys, math, collections, pcbnew
src = open(__file__.replace('buck_2912', 'c09_2912')).read(); exec(src[src.index('def rnd'):src.index('def arc_down')])
b = pcbnew.LoadBoard(sys.argv[1]); L = b.GetLayerName; mm = pcbnew.ToMM; VIA = pcbnew.PCB_VIA_T; KEEP = []; n = collections.Counter()
P = lambda q: pcbnew.VECTOR2I(round(q[0] * 1e6), round(q[1] * 1e6)); FP = {f.GetReference(): f for f in b.GetFootprints()}
def drop(o, k): b.Remove(o); KEEP.append(o); n[k] += 1
def track(net, lay, pts, w):
    for p, q in zip(pts, pts[1:]):
        t = pcbnew.PCB_ARC(b) if len(q) > 2 else pcbnew.PCB_TRACK(b)
        if len(q) > 2: t.SetMid(P(q[2:]))
        t.SetStart(P(p)); t.SetEnd(P(q)); t.SetWidth(round(w * 1e6)); t.SetLayer(b.GetLayerID(lay)); t.SetNet(b.FindNet(net)); b.Add(t)
def via(net, q, d=.5, micro=False):
    v = pcbnew.PCB_VIA(b); v.SetPosition(P(q)); v.SetNet(b.FindNet(net)); v.SetViaType(pcbnew.VIATYPE_MICROVIA if micro else pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(*map(b.GetLayerID, ('In6.Cu', 'B.Cu') if micro else ('F.Cu', 'B.Cu'))); v.SetWidth(round(d * 1e6)); v.SetDrill(100000 if micro else 300000); b.Add(v)
def place(ref, want, turns=(0, 90, 180, 270)):                       # want: pad number -> place; finds the turn that fits
    f = FP[ref]
    for a in turns:
        f.SetOrientationDegrees(a); pad = {p.GetNumber(): p.GetPosition() for p in f.Pads() if p.GetNumber()}; k = next(iter(want)); f.Move(P(want[k]) - pad[k])
        pad = {p.GetNumber(): (mm(p.GetPosition().x), mm(p.GetPosition().y)) for p in f.Pads() if p.GetNumber()}
        if all(math.dist(pad[i], q) < .02 for i, q in want.items()): return pad
    raise SystemExit(f'{ref} does not fit {want}')
OWN = {f'Net-({u}-{s})' for u in ('U101', 'U102') for s in ('SW', 'FB', 'EN')}
box = lambda v, x0, y0, x1, y1: x0 < mm(v.x) < x1 and y0 < mm(v.y) < y1
near = lambda v, *q: any(math.dist((mm(v.x), mm(v.y)), p) < .02 for p in q)
for t in list(b.GetTracks()):
    net, lay, s, e = t.GetNetname(), L(t.GetLayer()), t.GetStart(), t.GetEnd(); inside = box(s, 22, 29.5, 32, 43) and box(e, 22, 29.5, 32, 43)
    if t.Type() == VIA: go = net in OWN or near(s, (22.8, 30.957), (27.7, 30.957)) and net == '+5V' or net == 'GND' and near(s, (25.09, 37.19), (25.09, 39.2), (31.28, 37.19)) or net in ('+1V1', '+1V8') and near(s, (24.065, 39.35), (28.905, 39.35))
    else: go = net in OWN or inside and (net == '+5V' and lay == 'B.Cu' or net == 'GND' and lay == 'B.Cu' or net in ('+1V1', '+1V8') and lay == 'In6.Cu' or net == 'GND' and lay == 'F.Cu' and box(s, 25, 36.7, 25.95, 39.3) and box(e, 25, 36.7, 25.95, 39.3)) \
        or net == '+5V' and lay == 'In6.Cu' and near(s, (27.7, 30.957)) or net == '+5V' and lay == 'F.Cu' and near(e, (22.8, 30.957), (22.8, 30.96))
    if go: drop(t, net + ' ' + ('via' if t.Type() == VIA else lay))
for z in list(b.Zones()):
    if z.IsTeardropArea():
        c = z.GetBoundingBox().GetCenter()
        if z.GetNetname() in OWN or L(z.GetFirstLayer()) == 'In6.Cu' and box(c, 22, 29.5, 32.2, 43) and z.GetNetname() in ('+5V', '+1V1', '+1V8') or box(c, 22, 29.5, 32.2, 43) and z.GetNetname() in ('+5V', 'GND') and (L(z.GetFirstLayer()) == 'B.Cu' or z.GetNetname() == 'GND' and box(c, 24.9, 36, 26.6, 39.6)): drop(z, 'teardrop')
Y0 = 38.05
for (u, ind, rin, c10, c01, rt, rb, out), dx in ((('U101', 'L101', 'R110', 'C120', 'C121', 'R111', 'R112', '+1V1'), 0), (('U102', 'L102', 'R113', 'C124', 'C125', 'R114', 'R115', '+1V8'), 4.94)):
    X = lambda *q: [(x + dx, *r) if len(r) == 1 else (x + dx, r[0], r[1] + dx, r[2]) for x, *r in q]; one = lambda x, y: (x + dx, y); SW, FB, EN = (f'Net-({u}-{s})' for s in ('SW', 'FB', 'EN'))
    pin = place(u, {'3': one(23.845, Y0 + 1.138), '4': one(23.845, Y0 - 1.138), '1': one(25.745, Y0 + 1.138), '5': one(25.745, Y0 - 1.138)})
    y4 = Y0 - 1.138; place(c01, {'1': one(22.625, y4), '2': one(22.625, y4 + 1.02)}); place(c10, {'1': one(22.625, 35.05), '2': one(24.45, 35.05)}); place(rin, {'1': one(22.625, 33.42), '2': one(24.275, 33.42)})
    place(rb, {'1': one(25.745, 35.65), '2': one(26.385, 35.65)}); place(rt, {'2': one(25.745, 34.95), '1': one(26.385, 34.95)})
    ind1 = next(p.GetPosition() for p in FP[ind].Pads() if p.GetNumber() == '1'); assert abs(mm(ind1.x) - pin['3'][0]) < .01
    track(SW, 'B.Cu', [pin['3'], (pin['3'][0], mm(ind1.y))], .48)
    via('+5V', one(22.625, 30.957)); track('+5V', 'B.Cu', X((22.625, 30.957), (22.625, 33.42), (22.625, 35.05), (22.625, y4), (23.845, y4)), .4)
    track('GND', 'B.Cu', rnd(X((22.625, y4 + 1.02), (24.795, y4 + 1.02), (24.795, Y0 + 1.138)), .8), .3); track('GND', 'B.Cu', X((24.795, Y0 + 1.138), (24.795, 40.3)), .4); via('GND', one(24.795, 40.3)); via('GND', one(24.65, 34.7), .4)
    track(FB, 'B.Cu', X((25.745, y4), (25.745, 35.65), (25.745, 34.95)), .16)
    for q in ((24.275, 33.42), (25.745, Y0 + 1.138)): via(EN, one(*q), .25, True)
    track(EN, 'In6.Cu', rnd(X((24.275, 33.42), (24.95, 33.42), (24.95, 33.8), (25.3, 34.15), (25.3, 36.5), (25.745, 36.945), (25.745, Y0 + 1.138)), [.25, .25, .4, .4, .4]), .15); via(out, one(26.385, 34.95), .25, True)
# sense lines, the ground of the dividers, the feed
track('+1V1', 'In6.Cu', rnd([(26.385, 34.95), (26.385, 35.4), (26.25, 35.535), (26.25, 40.2), (25.95, 40.5), (25.95, 41.5)], [.15, .15, .3, .3]), .16)
track('+1V8', 'In6.Cu', rnd([(31.325, 34.95), (31.325, 38.0), (31.8, 38.475), (31.8, 39.03)], .4), .16)
via('GND', (26.785, 36.78), .4); via('GND', (26.785, 38.79), .4); track('GND', 'F.Cu', [(25.88, 36.78), (25.88, 38.79)], .5)
for y in (36.78, 38.79): track('GND', 'F.Cu', [(25.88, y), (26.785, y)], .4)
track('GND', 'B.Cu', rnd([(26.385, 35.65), (26.385, 36.05), (26.785, 36.45), (26.785, 36.78)], [.2, .2]), .2)
via('GND', (31.95, 35.65)); track('GND', 'B.Cu', [(31.325, 35.65), (31.95, 35.65)], .2)
track('+5V', 'F.Cu', [(23.0, 30.96), (22.625, 30.96)], .5); track('+5V', 'In6.Cu', rnd([(27.565, 30.957), (27.565, 29.9), (27.7, 29.765), (27.7, 27.2)], .3), .21)
print(dict(n)); b.Save(sys.argv[2])
open(sys.argv[2] + '.args', 'w').write('--in "22,29.5,32.2,43" "+5V,GND,+1V1,+1V8,Net-(U101-SW),Net-(U102-SW),Net-(U101-FB),Net-(U102-FB)"')
