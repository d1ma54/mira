#!/usr/bin/env python3
"""dac_2912.py IN OUT : +3.3VA of the DAC U#01, all 16 channels alike (29.12.2026, asked by the project manager).
Before: C#22, C#23 stood at the edge of the channel and hung on an 8 mm loop behind the supply pins 24, 27. After: they stand right under these pins, supply and ground
through vias are in the middle of their pads, the pins get straight 0.32 mm lines. Room for it: REFIO, FSADJ, COMP1, IA, COMP2 go straight under the chip instead of round it;
C#01 and C#02 change places, C#02 has its supply via in the pad, R#02 one row up. Ground of pins 15, 16 on one bar; pin 26 has its own via.
Lines that make room: RNG / BLEED / CONN on In1, In6 change their column 1.25 mm lower; a few I_SLOW, clamp lines and I2C_SDA; the four TX pairs of cell 4 pass between the vias in one bundle.
Exception: C1922 has no through via in the ground pad (RX, TRIG on In4 below it), its ground goes straight to a via 2.7 mm further."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lay import *; import lay
b = load(sys.argv[1]); G, A = 'GND', '+3.3VA'
def fit(pts, R):
    o = []
    for i in range(1, len(pts) - 1):
        a, m, c = pts[i-1:i+2]; u, v = math.dist(a, m), math.dist(m, c); k = max(-1, min(1, ((m[0]-a[0])*(c[0]-m[0]) + (m[1]-a[1])*(c[1]-m[1])) / u / v)); t = math.tan(math.acos(k) / 2); r = min(R, .48 * min(u, v) / t) if t > .01 else 0; o.append(round(r, 3) if r > .02 else 0)
    return o
def T(n, lay_, pts, w=.1, R=.3): track(n, lay_, pts, w, fit(pts, R))
X = lambda n: f'Net-(D{n}-K1{{slash}}A2)'; Y = 65.49
nets = {}
for f in b.GetFootprints():
    r = f.GetReference()
    if r[0] == 'U' and r[1:].isdigit() and int(r[1:]) % 100 == 1 and 7 <= int(r[1:]) // 100 <= 22 and f.GetValue().startswith('MS9714'): nets[int(r[1:]) // 100] = f
# the channel nets IA, IB have one name in all channels: address them by the full name
def full(f, n): return next(p for p in f.Pads() if p.GetNumber() == n).GetNetname()
def netof(n):
    if n in FULL: return b.FindNet(FULL[n])
    return next(x for k, x in b.GetNetInfo().NetsByName().items() if short(str(k)) == n)
lay.netof = netof; FULL = {}
def drop(net, side, x0, y0, x1, y1, ax, lays):
    """pieces (no vias) of the net with both ends in the box of the half cell"""
    I = lambda q: x0 <= side * (q[0] - ax) <= x1 and y0 <= q[1] <= y1; k = 0
    for t in list(b.GetTracks()):
        if t.Type() != VT and t.GetNetname() == net and L(t.GetLayer()) in lays and I(P(t.GetStart())) and I(P(t.GetEnd())): off(t); k += 1
    return k
# ---- the row R#03, C#04, R#04, R#06, R#07 0.03 mm lower, with everything that ends on it
rows = {round(P(p.GetPosition())[1], 3) for c in nets for r in ('03', '04', '06', '07') for p in fp(f'R{c}{r}').Pads()}; print('row', rows)
for c in nets: [shift(q, 0, .03) for q in (f'R{c}03', f'C{c}04', f'R{c}04', f'R{c}06', f'R{c}07')]
for t in b.GetTracks():
    if not 22 < P(t.GetStart())[0] < 152: continue
    e = [abs(P(q)[1] - 66.5) < .002 for q in (t.GetStart(), t.GetEnd())]
    if not any(e): continue
    if t.Type() == VT: t.SetPosition(V((P(t.GetPosition())[0], 66.53))); continue
    if t.Type() == ARC: assert all(e) or 1, P(t.GetStart()); 
    if t.Type() == ARC and not all(e): m = t.GetMid(); t.SetMid(pcbnew.VECTOR2I(m.x, m.y + 15000))
    if e[0]: t.SetStart(V((P(t.GetStart())[0], 66.53)))
    if e[1]: t.SetEnd(V((P(t.GetEnd())[0], 66.53)))
# ---- the column change of the switch lines 1.25 mm lower
for t in b.GetTracks():
    n = short(t.GetNetname()); l = L(t.GetLayer())
    if t.Type() == VT or l not in ('In1.Cu', 'In6.Cu') or n.split('_')[0].rstrip('0123456789') not in ('RNG', 'BLEED', 'CONN'): continue
    q = [P(t.GetStart()), P(t.GetEnd())]; ax = 30.825 + 16 * round((q[0][0] - 30.825) / 16); s = 1 if l == 'In1.Cu' else -1
    if not all(3.9 < s * (x - ax) < 6.4 for x, y in q) or not any(64.4 < y < 66.3 for x, y in q): continue
    mark(t.GetNetname(), *q); lo = lambda p: V((P(p)[0], P(p)[1] + 1.25))
    if t.Type() == ARC: a, m, e = t.GetStart(), t.GetMid(), t.GetEnd(); t.SetStart(lo(a)); t.SetMid(lo(m)); t.SetEnd(lo(e)); continue
    if 64.4 < q[0][1] < 66.3: t.SetStart(lo(t.GetStart()))
    if 64.4 < q[1][1] < 66.3: t.SetEnd(lo(t.GetEnd()))
nodrops(20, 59, 152, 67.4)
for k in range(8):
    ax = 30.825 + 16 * k
    for s in (1, -1):
        for x, y in ((1.95, 59.62), (3.902, 59.62), (7.29, 63.9)): novia(A, (ax + s * x, y))
        novia(G, (ax + s * 2.926, 59.62)); novia(G, (ax + s * 7.29, 60.14)); fvia(A, (ax + s * 7.29, 60.14))
        for x, y in ((1.625, Y), (3.575, Y)): fvia(A, (ax + s * x, y), .4)
        for x, y in ((2.645, Y), (2.925, 62.48)) + (((4.595, Y),) if (k, s) != (4, 1) else ()): fvia(G, (ax + s * x, y), .4)
        fvia(G, (ax + s * 7.29, 62.93))
    for c, s in ((15 + k, 1), (7 + k, -1)):
        f = nets[c]; assert math.dist(P(f.GetPosition()), (ax, P(f.GetPosition())[1])) < .02; lay_ = 'F.Cu' if s == 1 else 'B.Cu'; Q = lambda x, y: (ax + s * x, y); p = lambda n: at(f'U{c}01.{n}')
        N = {n: full(f, str(n)) for n in (15, 17, 18, 19, 21, 22, 23, 24, 26)}; FULL.clear(); FULL.update({short(v): v for v in N.values()}); R_, L_ = ('R', 'L') if s == 1 else ('L', 'R')
        drop(N[24], s, -8, 59, 8, 66.2, ax, (lay_,)); drop(N[15], s, -4.7, 59.4, -2.6, 65.2, ax, (lay_,)); drop(N[26], s, 2.6, 59.4, 3.3, 64.2, ax, (lay_,)); drop(N[15], s, -7.6, 61.9, 7.6, 63, ax, (lay_,))
        for n in (17, 18, 19, 23): drop(N[n], s, -8, 59, 8, 66.2, ax, (lay_,))
        drop(N[22], s, .2, 62.5, 6.6, 66.6, ax, (lay_,)); drop(N[21], s, -6.6, 63, -.2, 66.6, ax, (lay_,))
        put(f'C{c}23', '1', Q(1.625, Y), R_); put(f'C{c}22', '1', Q(3.575, Y), R_)
        for r, y in (('C%d01', 62.93), ('C%d02', 60.14), ('R%d02', 61.07)): r %= c; shift(r, 0, y - at(r + '.1')[1])
        T(A, lay_, [p(24), Q(1.625, Y)], .32); T(A, lay_, [p(27), Q(3.575, Y)], .32); T(G, lay_, [p(26), Q(2.925, 62.48)], .3)
        if (k, s) == (4, -1): T(G, lay_, [p(16), Q(-3.575, 64.98), Q(-7.29, 64.98), Q(-7.29, Y)], .2, .2)
        else: T(G, lay_, [p(16), Q(-3.575, 64.98), Q(-4.595, 64.98), Q(-4.595, Y)], .2, .2)
        T(G, lay_, [p(15), Q(-4.225, 64.98)], .2)
        for n, r, y in ((17, 'C%d01.1', 62.93), (18, 'R%d01.1', 62.0), (19, 'C%d02.1', 60.14), (22, 'R%d02.1', 61.07), (23, 'C%d03.1', 62.0)): q = p(n); e = at(r % c); assert abs(e[1] - y) < .01, (r % c, e); T(short(N[n]), lay_, [q, (q[0], y), e], .1, .3)
        q, e = p(22), at(f'R{c}06.1'); T('IA', lay_, [q, (q[0], e[1]), e], .1, .1); q, e = p(21), at(f'R{c}04.1'); T('IB', lay_, [q, (q[0], e[1]), e], .1, .1)
        e = at(f'R{c}03.1'); T('IB', lay_, [(q[0], 65.955), (e[0], 65.955), e], .1, .3)
FULL.clear()
ax = 30.825 + 64; fvia(G, (ax + 7.29, Y), .4); T(G, 'F.Cu', [at('C1922.2'), (ax + 7.29, Y)], .3)
# ---- the supply area reaches the new vias
area(A, 'In3.Cu', (90, 60), [(20.15, 44.0), (23.55, 44.0), (23.55, 58.6), (150.4, 58.6), (150.4, 66.0), (20.15, 66.0)])
# ---- single lines
def re(k, net, lay_, old, pts, w=.12, R=.3):
    """takes the straight pieces away that are listed by both ends, draws pts"""
    ax = 30.825 + 16 * k
    for q in old:
        h = [t for t in b.GetTracks() if t.Type() != VT and short(t.GetNetname()) == net and L(t.GetLayer()) == lay_ and any(near(P(t.GetStart()), (ax + a[0], a[1])) and near(P(t.GetEnd()), (ax + c[0], c[1])) for a, c in ((q[:2], q[2:]), (q[2:], q[:2])))]; assert len(h) == 1, (k, net, q, len(h)); off(h[0])
    T(net, lay_, [(ax + x, y) for x, y in pts], w, R)
def mv(k, net, x, y, y2, w=.4): ax = 30.825 + 16 * k; novia(net, (ax + x, y)); fvia(net, (ax + x, y2), w)
V1, V2 = 60.605, 61.535
mv(0, 'I_SLOW0', 4.075, 61.95, V1); re(0, 'I_SLOW0', 'F.Cu', [(4.075, 60.55, 4.075, 61.95), (6.925, 57.7, 4.075, 60.55)], [(6.925, 57.7), (4.075, 60.55), (4.075, V1)]); re(0, 'I_SLOW0', 'In4.Cu', [(4.075, 61.95, -6.625, 72.65), (-6.625, 72.65, -6.625, 75.5)], [(4.075, V1), (4.075, 62.125), (-6.625, 72.825), (-6.625, 75.5)])
n = X(419); mv(2, n, 4.175, 60.75, V1); re(2, n, 'In1.Cu', [(-5.375, 58.9, -3.525, 60.75), (-3.525, 60.75, 4.175, 60.75)], [(-5.375, 58.9), (-3.67, V1), (4.175, V1)], .1); re(2, n, 'In6.Cu', [(4.175, 60.75, 6.225, 58.7), (6.225, 58.7, 6.225, 49.0)], [(4.175, V1), (6.225, 58.555), (6.225, 49.0)], .1)
re(2, 'I_SLOW10', 'In1.Cu', [(-7.075, 57.75, 1.275, 66.1), (1.275, 66.1, 3.725, 66.1)], [(-7.075, 57.75), (-4.8, 60.025), (-4.7, 60.025), (1.375, 66.1), (2.075, 66.1)], R=.24)
novia('I_SLOW10', (62.825 + 3.725, 66.1)); micro('I_SLOW10', (62.825 + 2.075, 66.1), True); re(2, 'I_SLOW10', 'F.Cu', [(3.725, 66.1, 5.775, 66.1)], [(2.075, 66.1), (5.775, 66.1)])
re(2, 'I_SLOW3', 'In1.Cu', [(-7.475, 58.25, -3.475, 62.25), (-3.475, 62.25, -3.475, 67.65)], [(-7.475, 58.25), (-4.085, 61.64), (-4.085, 67.04), (-3.475, 67.65)])
re(3, 'I_SLOW11', 'In4.Cu', [(-7.9, 57.75, 6.65, 72.3), (6.65, 72.3, 6.65, 75.5)], [(-7.9, 57.75), (-7.9, 58.2), (6.65, 72.75), (6.65, 75.5)])
mv(5, 'I_SLOW12', 4.175, 61.25, V2); re(5, 'I_SLOW12', 'In1.Cu', [(-2.825, 61.25, 4.175, 61.25), (-7.925, 66.35, -2.825, 61.25)], [(-7.925, 66.35), (-3.11, V2), (4.175, V2)]); re(5, 'I_SLOW12', 'In4.Cu', [(4.175, 61.25, 6.725, 58.7), (6.725, 58.7, 7.925, 58.7)], [(4.175, V2), (7.01, 58.7), (7.925, 58.7)])
n = X(510); mv(5, n, -2.425, 60.75, V1); re(5, n, 'In6.Cu', [(6.075, 58.2, 3.525, 60.75), (3.525, 60.75, -2.425, 60.75)], [(6.075, 58.2), (3.67, V1), (-2.425, V1)], .1); re(5, n, 'In4.Cu', [(-2.425, 60.75, -3.025, 60.15), (-3.025, 60.15, -4.625, 60.15)], [(-2.425, V1), (-2.88, 60.15), (-4.625, 60.15)], .1)
n = X(512); re(5, n, 'In1.Cu', [(-4.7, 59.55, -4.0, 60.25), (-4.0, 60.25, 4.2, 60.25), (4.2, 60.25, 4.25, 60.3)], [(-4.7, 59.55), (-4.12, 60.13), (4.08, 60.13), (4.25, 60.3)], .1)
re(5, 'I_SLOW5', 'In6.Cu', [(7.875, 58.45, -.625, 66.95), (-.625, 66.95, -2.175, 66.95)], [(7.875, 58.45), (7.875, 58.535), (-.54, 66.95), (-2.175, 66.95)])
novia('I_SLOW4', (110.825 - 6.925, 65.9)); micro('I_SLOW4', (110.825 - 6.915, 65.95), True); re(4, 'I_SLOW4', 'F.Cu', [(5.475, 65.9, 5.275, 66.1), (9.075, 65.9, 5.475, 65.9), (5.275, 66.1, 2.075, 66.1)], [(9.075, 65.95), (5.425, 65.95), (5.275, 66.1), (2.075, 66.1)])
re(5, 'I_SLOW4', 'In1.Cu', [(-6.725, 66.1, -6.925, 65.9), (2.075, 66.1, -6.725, 66.1)], [(-6.915, 65.95), (-6.775, 66.1), (2.075, 66.1)])
re(6, 'I_SLOW14', 'In1.Cu', [(-5.15, 59.2, -5.15, 52.15), (3.45, 67.8, -5.15, 59.2), (3.45, 68.15, 3.45, 67.8)], [(-5.15, 52.15), (-5.15, 59.48), (3.45, 68.08), (3.45, 68.15)])
re(6, 'I2C_SDA', 'In4.Cu', [(-14.975, 46.25, -4.425, 56.8), (-4.425, 56.8, -4.425, 77.55), (-4.425, 77.55, -2.675, 79.3)], [(-14.975, 46.25), (-4.085, 57.14), (-4.085, 77.89), (-2.675, 79.3)], .1)
# ---- cell 4: TX0..TX3 on In4 in one bundle between the vias of the front and the back channel; the lengths stay
ax = 30.825 + 64; g = math.tan(math.pi / 8)
def pair(net, xs, y0, y1, turns):
    """vertical line at xs[0] from y0, then for every turn (x, y): 45 degrees from y on until x; ends at y1"""
    wipe(net, ax + min(xs, turns[-1][0]) - .02, y0 - .001, ax + max(xs, turns[-1][0]) + .02, y1 + .001, ('In4.Cu',), False); pts = [(xs, y0)]; x = xs
    for xn, y in turns: pts += [(x, y), (xn, y + xn - x)]; x = xn
    track(net, 'In4.Cu', [(ax + u, v) for u, v in pts + [(x, y1)]], .09, [.65] * (2 * len(turns)))
for net, xs, top, end, gate, last in (('TX0_P', -6.83, 45.9466, 71.4479, -1.04, 2.04), ('TX0_N', -6.53, 46.0366, 71.4479, -.74, 2.34), ('TX1_P', -6.24, 45.9496, 71.2029, -.45, 2.63), ('TX1_N', -5.94, 46.0396, 71.2029, -.15, 2.93),
                                      ('TX2_P', -.445, 54.6871, 70.9579, .145, 3.22), ('TX2_N', -.145, 54.6871, 70.9579, .445, 3.52), ('TX3_P', .145, 54.4421, 70.7119, .735, 3.81), ('TX3_N', .445, 54.4421, 70.7119, 1.035, 4.11)):
    d = gate + 1.04; y1 = 57.92 - (xs + 6.83) * g if net[2] in '01' else 60.45 - (xs + .445) * g
    pair(net, xs, top, end, [(gate, y1), (last, 66.45 - d * g)])
done(sys.argv[2])
