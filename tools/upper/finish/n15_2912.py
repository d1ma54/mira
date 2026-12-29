#!/usr/bin/env python3
"""n15_2912.py IN OUT : -15 V in the manner of +15 V (29.12.2026, asked by the project manager): the current passes the capacitor first, one even width per line.
Before: the vias of U#06 and U#07 stood on the line in front of C#18 / C#20, the capacitors hung on 3.6 and 2.3 mm stubs behind them.
After: both capacitors stand right under the supply pin, the same vias are now in their pads, a straight 0.4 mm track goes to the pin; the grounds are vias in the pads.
The front and the back channel share the vias (the places are mirror images). U#04: via level with C#14; U#05: one arc from the via to C#16; 0.4 mm up to the capacitor,
0.2 mm (80 % of the pin) behind it. U107: 0.5 -> 0.4 mm (80 % of the smallest pad, C164), inner layer 0.3 -> 0.4, feedback 0.21 -> 0.4 like U106.
Moved for it: +15 V C#15 -> U#06 (0.5 mm to R#13 stays, specification 12.6); on In4 TX2 (channel 4 / 12), TRIG and LINK_CLK (5 / 13).
Teardrops afterwards: drops_silk.py IN OUT --in RECTANGLES NETS (this script prints the arguments)."""
import sys, math, collections, pcbnew
src = open(__file__.replace('n15_2912', 'c09_2912')).read(); exec(src[src.index('def rnd'):src.index('def arc_down')])
b = pcbnew.LoadBoard(sys.argv[1]); L = b.GetLayerName; mm = pcbnew.ToMM; VIA = pcbnew.PCB_VIA_T; KEEP = []; n = collections.Counter(); rects = collections.defaultdict(list)
OUT = {'F.Cu': 1, 'B.Cu': -1}; YC = 78.3; Q = .3 * (math.sqrt(2) - 1)
def drop(o, k): b.Remove(o); KEEP.append(o); n[k] += 1
def length(net): return sum(mm(t.GetLength()) for t in b.GetTracks() if t.Type() != VIA and t.GetNetname().split('/')[-1] == net and L(t.GetLayer()) == 'In4.Cu')
PAIRS = ('TX2_P', 'TX2_N', 'TRIG_P', 'TRIG_N', 'LINK_CLK_P', 'LINK_CLK_N'); before = {q: length(q) for q in PAIRS}
FULL = {t.GetNetname().split('/')[-1]: t.GetNetname() for t in b.GetTracks()}
for k in range(8):
    ax = 30.825 + 16 * k; X = lambda v: mm(v.x) - ax; Y = lambda v: mm(v.y); P = lambda x, y: pcbnew.VECTOR2I(round((ax + x) * 1e6), round(y * 1e6))
    def track(net, lay, pts, w):
        for p, q in zip(pts, pts[1:]):
            t = pcbnew.PCB_ARC(b) if len(q) > 2 else pcbnew.PCB_TRACK(b)
            if len(q) > 2: t.SetMid(P(*q[2:]))
            t.SetStart(P(*p[:2])); t.SetEnd(P(*q[:2])); t.SetWidth(round(w * 1e6)); t.SetLayer(b.GetLayerID(lay)); t.SetNet(b.FindNet(net)); b.Add(t)
    def both(net, pts, w):
        for lay, m in OUT.items(): track(net, lay, [tuple(m * v if i % 2 == 0 else v for i, v in enumerate(p)) for p in pts], w)
    for t in list(b.GetTracks()):
        net, s, e = t.GetNetname(), t.GetStart(), t.GetEnd(); lay = L(t.GetLayer()); m = OUT.get(lay, 0); x0, x1 = sorted((m * X(s), m * X(e))); y0, y1 = sorted((Y(s), Y(e)))
        if max(abs(X(s)), abs(X(e))) > 8 or y0 < 74 or y1 > 84: continue
        if t.Type() == VIA:
            if net == '-15V' and abs(abs(X(s)) - 1.5) < .03 and abs(Y(s) - 78.2) < .03: t.SetPosition(P(math.copysign(1.5, X(s)), 78.36)); n['via moved'] += 1
        elif net == '-15V' and m and (x1 < -4.2 or x0 > 4.2 or x1 < -.5 and 78 < y0 and y1 < 78.5 or x0 > 2.6 and y0 > 81.7): drop(t, '-15V')
        elif net == 'GND' and m and 81.6 < y0 and y1 < 82.2 and mm(t.GetLength()) < .4 and (-7.6 < x0 and x1 < -6.9 or 4 < x0 and x1 < 4.7): drop(t, 'GND bits under the old pads')
        elif net == '+15V' and m and x0 > -4.4 and x1 < -3.5 and y1 < 80.8: drop(t, '+15V')
    for z in list(b.Zones()):
        if not z.IsTeardropArea(): continue
        c = z.GetBoundingBox().GetCenter(); m = OUT.get(L(z.GetFirstLayer()), 0); x, y = m * X(c), Y(c)
        if not m or abs(x) > 8 or not 74 < y < 84: continue
        if z.GetNetname() == '-15V' and (abs(x) > 4.1 and y < 82.5 or -1.9 < x < -.3 and 77.9 < y < 78.8 or 2.2 < x < 4.2 and y > 81.9) or z.GetNetname() == '+15V' and -4.7 < x < -3.3 and y < 80.7: drop(z, 'teardrop')
    for side, base in ((1, 15 + k), (-1, 7 + k)):
        for ref, x in ((f'C{base}18', -4.55), (f'C{base}20', 4.55)):
            h = b.FindFootprintByReference(ref); h.SetPosition(P(side * x, YC + .51)); q = {p.GetNetname(): (X(p.GetPosition()), Y(p.GetPosition())) for p in h.Pads()}
            assert math.dist(q['-15V'], (side * x, YC)) < .02 and math.dist(q['GND'], (side * x, YC + 1.02)) < .02, (ref, q)
    for x in (-4.55, 4.55):
        v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, YC + 1.02)); v.SetNet(b.FindNet('GND')); v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetWidth(500000); v.SetDrill(300000); b.Add(v)
        both('-15V', [(x, YC), (x, 74.683)], .4)
    both('-15V', [(-1.5, 78.36), (-.51, 78.36)], .4); both('-15V', rnd([(2.64, 81.82), (2.64, 83.0), (3.9, 83.0)], .8), .4)
    both('+15V', rnd([(-4.35, 80.79), (-4.35, 80.24), (-3.6, 79.49), (-3.6, 76.957)], [1.1, 1.1]), .4)
    rects['-15V'].append(f'{ax - 5.2:.3f},74,{ax + 5.2:.3f},83.4'); rects['+15V'].append(f'{ax - 4.7:.3f},76.5,{ax + 4.7:.3f},80.9')
    # ---- fast pairs on In4
    def cut(net, y0, y1):                                                          # takes away the pieces of net between y0 and y1; a straight piece reaching out is cut there
        for t in list(b.GetTracks()):
            if t.Type() == VIA or t.GetNetname() != net or L(t.GetLayer()) != 'In4.Cu' or max(abs(X(t.GetStart())), abs(X(t.GetEnd()))) > 9: continue
            s, e = sorted((t.GetStart(), t.GetEnd()), key=Y)
            if Y(e) <= y0 + 1e-4 or Y(s) >= y1 - 1e-4: continue
            for p, q in ((s, y0), (e, y1)):
                if (Y(p) < q - 1e-4 if p is s else Y(p) > q + 1e-4): assert t.GetClass() == 'PCB_TRACK' and abs(X(s) - X(e)) < 1e-3, (net, Y(s), Y(e)); track(net, 'In4.Cu', [(X(p), Y(p)), (X(p), q)], .09)
            drop(t, net.split('/')[-1])
    def x_at(net, y):
        return next(X(t.GetStart()) for t in b.GetTracks() if t.Type() != VIA and t.GetNetname() == net and L(t.GetLayer()) == 'In4.Cu' and abs(X(t.GetStart())) < 9 and abs(X(t.GetStart()) - X(t.GetEnd())) < 1e-3 and min(Y(t.GetStart()), Y(t.GetEnd())) - 1e-4 <= y <= max(Y(t.GetStart()), Y(t.GetEnd())) + 1e-4)
    def bow(net, s, u, v, r=.3):                                                   # sideways by s between u and v and back
        x = x_at(net, u); cut(net, u - .2, v + abs(s) + .2); track(net, 'In4.Cu', rnd([(x, u - .2), (x, u), (x + s, u + abs(s)), (x + s, v), (x, v + abs(s)), (x, v + abs(s) + .2)], r), .09)
    if k == 4:
        bow(FULL['TX2_P'], .2, 77.7, 79.72); bow(FULL['TX2_N'], .2, 77.7 - Q, 79.72 + Q)
    if k == 5:
        for t in b.GetTracks():                                                    # the length loops of TRIG_P 0.2 mm up, to make room below
            if t.Type() != VIA and t.GetNetname() == FULL['TRIG_P'] and L(t.GetLayer()) == 'In4.Cu' and -6 < X(t.GetStart()) < -5 and -6 < X(t.GetEnd()) < -5:
                y0, y1 = sorted((Y(t.GetStart()), Y(t.GetEnd()))); up = pcbnew.VECTOR2I(0, -200000)
                if 75.9 < y0 and y1 < 77.8: t.Move(up); n['TRIG_P loops'] += 1
                elif abs(y1 - 75.9061) < .001 or abs(y0 - 77.7907) < .001:
                    q = pcbnew.VECTOR2I(t.GetStart().x, round((75.7061 if y1 < 77 else 77.5907) * 1e6)); (t.SetEnd if (Y(t.GetEnd()) > Y(t.GetStart())) == (y1 < 77) else t.SetStart)(q)
        bow(FULL['TRIG_N'], -.2, 77.93, 79.72); bow(FULL['TRIG_P'], -.2, 77.93 - Q, 79.72 + Q)
        for net, xa, ya, xe, ye, c, r in (('LINK_CLK_P', .11, 72.4971, 6.345, 82.6, 72.93, (.65, .35)), ('LINK_CLK_N', .41, 72.4971, 6.645, 82.5, 72.93 - .3 * math.sqrt(2), (.35, .65))):
            xa, xe = x_at(FULL[net], 74), x_at(FULL[net], 82); cut(FULL[net], ya, ye); track(FULL[net], 'In4.Cu', rnd([(xa, ya), (xa, xa + c), (xe, xe + c), (xe, ye)], list(r)), .09)
# ---- the regulator
P0 = lambda q: pcbnew.VECTOR2I(round(q[0] * 1e6), round(q[1] * 1e6))
for t in list(b.GetTracks()):                                                      # inner layer: into the top via of the row instead of sideways into the middle one
    if t.Type() != VIA and t.GetNetname() == '-15V' and L(t.GetLayer()) == 'In6.Cu' and mm(t.GetStart().x) > 150 and (mm(t.GetStart().x) < 151.5 or mm(t.GetEnd().x) < 151.5) and mm(t.GetStart().y) < 49.1: drop(t, 'In6')
pts = rnd([(150.65, 44.2), (150.65, 45.2), (151.575, 46.125), (151.575, 46.9)], .8)
for p, q in zip(pts, pts[1:]):
    t = pcbnew.PCB_ARC(b) if len(q) > 2 else pcbnew.PCB_TRACK(b)
    if len(q) > 2: t.SetMid(P0(q[2:]))
    t.SetStart(P0(p)); t.SetEnd(P0(q)); t.SetWidth(400000); t.SetLayer(b.GetLayerID('In6.Cu')); t.SetNet(b.FindNet('-15V')); b.Add(t)
for t in b.GetTracks():
    if t.Type() == VIA or not (mm(t.GetStart().x) > 143 and mm(t.GetStart().y) < 49.1): continue
    if t.GetNetname() == '-15V' and L(t.GetLayer()) in ('B.Cu', 'In6.Cu') or t.GetNetname() == 'Net-(U107-ADJ)': t.SetWidth(400000); n['regulator'] += 1
for z in list(b.Zones()):
    if z.IsTeardropArea() and (z.GetNetname() == 'Net-(U107-ADJ)' or z.GetNetname() == '-15V' and mm(z.GetBoundingBox().GetCenter().y) < 49.1 and mm(z.GetBoundingBox().GetCenter().x) > 143): drop(z, 'teardrop')
print(dict(n)); [print('  ', q, 'In4 length', round(before[q], 3), '->', round(length(q), 3)) for q in PAIRS]
b.Save(sys.argv[2]); r15 = '143,36,153.6,49.2'
open(sys.argv[2] + '.args', 'w').write(' '.join((f'--in "{";".join(rects["-15V"] + [r15])}" "-15V"', f'--in "{";".join(rects["+15V"])}" "+15V"', f'--in "{r15}" "Net-(U107-ADJ)"')))
