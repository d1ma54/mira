#!/usr/bin/env python3
"""chan_2912.py IN OUT : supplies and ground of the channel amplifiers, all 16 channels alike (29.12.2026, asked by the project manager).
2.8 V amplifiers U4xx / U5xx: the bypass capacitor had its ground through a 15 mm track of 0.1 mm round the resistors; now a straight 0.3 mm track of 3.7 mm goes to one through via on the border
of two cells, shared with the capacitor of the next cell on the other side. Lines on that border step aside. +3V3 band y 46.7: the capacitors stand on the line and over their ground line, the stubs go into the pin middle.
+15 V: C#11 0.28 mm up, two plain right angles instead of slanted arcs; C#17, C#19 and their vias 0.25 mm, so that U#07 is fed straight; pin 11 of U#05 is fed on the inner layer instead of a 0.1 mm wriggle
between the pads of R#13. Ground of R#17: one right angle to a via at the same height."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lay import *; import lay
b = load(sys.argv[1]); G = 'GND'
_n = lay.netof; lay.netof = lambda n: b.FindNet(n) if n.startswith('/') else _n(n)       # FB is a name of every channel: full names
def fit(pts, R):
    o = []
    for i in range(1, len(pts) - 1):
        a, m, c = pts[i-1:i+2]; u, v = math.dist(a, m), math.dist(m, c); k = max(-1, min(1, ((m[0]-a[0])*(c[0]-m[0]) + (m[1]-a[1])*(c[1]-m[1])) / u / v)); t = math.tan(math.acos(k) / 2); r = min(R, .48 * min(u, v) / t) if t > .01 else 0; o.append(round(r, 3) if r > .02 else 0)
    return o
class C:
    """one half cell: x goes outward from the middle of the cell, mirrored on the back"""
    def __init__(s, k, side): s.k, s.s, s.ax = k, side, 30.825 + 16 * k; s.o = 'F.Cu' if side == 1 else 'B.Cu'; s.i = 'In1.Cu' if side == 1 else 'In6.Cu'; s.base = (15 if side == 1 else 7) + k
    def q(s, x, y): return (s.ax + s.s * x, y)
    def r(s, p): return (s.s * (p[0] - s.ax), p[1])
    def T(s, n, l, pts, w=.1, R=.3): pts = [at(p) if isinstance(p, str) else s.q(*p) for p in pts]; track(n, l, pts, w, fit(pts, R))
    def items(s, n, l, x0, y0, x1, y1):
        for t in list(b.GetTracks()):
            if t.Type() == VT or short(t.GetNetname()) != n or L(t.GetLayer()) != l: continue
            a, c = s.r(P(t.GetStart())), s.r(P(t.GetEnd()))
            if all(x0 <= z[0] <= x1 and y0 <= z[1] <= y1 for z in (a, c)): yield t, a, c
    def wipe(s, n, l, *box): h = [t for t, a, c in s.items(n, l, *box)]; [off(t) for t in h]; return len(h)
    def via(s, n, x, y, w=.5): fvia(n, s.q(x, y), w)
    def nv(s, n, x, y): novia(n, s.q(x, y))
    def R(s, x): return x if s.s == 1 else {'R': 'L', 'L': 'R'}.get(x, x)
def amp(c):
    """the 2.8 V bypass capacitor of the half cell"""
    for f in b.GetFootprints():
        if f.GetReference()[0] == 'C' and f.IsFlipped() == (c.s == -1) and {short(p.GetNetname()) for p in f.Pads()} >= {'+2V8', G}:
            p = c.r(at(f.GetReference() + '.1'))
            if math.dist(p, (-4.03, 51.7)) < .02: return f.GetReference()
def at2(c, x, y):
    """the ground pad of the range resistor"""
    return next(f.GetReference() for f in b.GetFootprints() if f.GetReference()[0] == 'R' and f.IsFlipped() == (c.s == -1) and any(near(c.r(P(p.GetPosition())), (x, y)) and p.GetNetname() == G for p in f.Pads()))
nodrops(20, 46, 152, 53); H = [C(k, s) for k in range(8) for s in (1, -1)]; AMP = {(c.k, c.s): amp(c) for c in H}
# ---- 1. shared vias
for k in range(8):
    f = C(k, 1)
    for s in (1, -1):
        for n, y in (('+15V', 80.79), (G, 81.81)): f.nv(n, s * 5.75, y); f.via(n, s * 5.5, y, .4)
        f.nv(G, s * 4.35, 81.81); f.via(G, s * 4.31, 81.81, .4); f.nv(G, s * 7.24, 69.9); f.via(G, s * 7.24, 70.37 if (k, s) != (4, 1) else 69.9)
    f.nv(G, 0, 71.03); f.via(G, 0, 70.85, .4)
for c in H:
    n = c.base; o, i, k, s = c.o, c.i, c.k, c.s
    # ---- 2. bypass of the 2.8 V amplifier
    a = AMP[k, s]; assert a, (k, s)
    c.wipe('+2V8', o, -4.2, 51.4, -2.9, 51.8); u = next(f for f in b.GetFootprints() if f.GetValue() == 'TPH2502-VR' and near(P(next(p for p in f.Pads() if p.GetNumber() == '8').GetPosition()), c.q(-2.4625, 51.475)))
    pin(a, '1', c.q(-4.03, 51.8)); c.T('+2V8', o, [a + '.1', (-3.5, 51.8), (-3.5, 51.475), u.GetReference() + '.8'], .15, .16)
    c.wipe(G, o, -6.8, 47.9, -3.9, 52.8); c.wipe(G, o, -6.8, 47.6, .5, 48.1); c.wipe(G, o, .1, 47.3, .5, 48.1)
    if (k, s) in ((1, -1), (6, 1)): c.wipe(G, o, -7, 47.3, .5, 48.1); novia(G, *[c.q(x, y) for x, y in (((-6.95, 47.8), (-2.45, 48.0)) if k == 1 else ((-5.45, 48.0), (-2.45, 48.0)))])
    if (k, s) == (5, -1):                                                                      # the pull-downs of U501 use the inner line of this cell: now to a micro on the resistor row
        g5 = lambda *q: wipe(G, *q, ('In6.Cu',), False); g5(110.2, 44.6, 110.4, 45.05); g5(108.6, 44.9, 110.4, 46.7); g5(108.6, 46.6, 108.75, 51.2)
        p5 = [(110.325, 44.7), (110.325, 45.0), (108.675, 46.65), (108.675, 50.975), (107.85, 51.8)]; micro(G, (107.85, 51.8))
    c.wipe(G, i, .7, 49.6, 4.4, 51.9); c.wipe(G, i, -.6, 46.4, 2, 50.3)
    mp = [c.r(P(t.GetPosition())) for t in b.GetTracks() if t.Type() == VT and t.GetNetname() == G and t.GetWidth(t.TopLayer()) == 250000 and near(c.r(P(t.GetPosition())), (1.35, 49.525), .5)]; assert len(mp) == 1, (k, s, mp); mx = mp[0][0]
    if abs(mx - 1.7625) > .02: print('pin 4 micro off the middle: cell', k, s, round(mx, 3))
    c.T(G, i, [(.4375, 47.35), (.4375, 49.525 - min(.625, mx - .4375)), (min(1.0625, mx), 49.525), (mx, 49.525)] if s == 1 else [(-.4375, 47.35), (-.4375, 46.62), (1.125, 46.62)] + ([(1.125, 48.8875), (1.7625, 49.525)] if mx > 1.5 else [(mx, 49.525)]), .1, .5)
    h = [t for t in b.GetTracks() if t.Type() == VT and t.GetNetname() == G and t.GetWidth(t.TopLayer()) == 250000 and near(c.r(P(t.GetPosition())), (4.265, 51.8), .02)]; assert len(h) == 1, (k, s); off(h[0])
    c.wipe(G, o, 4.2, 51.3, 4.95, 51.9); c.T(G, o, [(4.41, 51.8), (4.41, 51.35), (4.91, 51.35)], .1, .2)
    if (k, s) == (5, -1): track(G, 'In6.Cu', p5, .1, fit(p5, .5)); track(G, 'B.Cu', [at('R255.2'), (107.85, 51.8)], .2)
    # ---- 3. band +3V3
    if (k, s) == (1, 1): novia(G, (54.375, 47.1)); wipe(G, 54.3, 47.0, 54.98, 47.5, ('F.Cu',), False)
    cap = f'C{(268 if s == 1 else 260) + k}'; g = c.r(at(cap + '.2')); assert abs(g[0] - 8.075) < .15, (cap, g); EX = (k, s) in ((3, 1), (7, -1), (4, 1))
    if not EX:                                                                                 # in three cells a via of the shift register clock stands there: the capacitor stays
        pin(cap, '1', c.q(7.675, 46.74)); c.wipe(G, o, 7.6, 47.3, 8.2, 47.85); x = 7.675; c.T(G, o, [cap + '.2', (x, 47.9)], .1)
        for t, p, e in list(c.items(G, o, 7.6, 47.5, 7.75, 51.0)): 
            if min(p[1], e[1]) < 47.85 and t.Type() != ARC and abs(p[0] - e[0]) < .01: hi = max(p, e, key=lambda z: z[1]); w = mm(t.GetWidth()); off(t); c.T(G, o, [(x, 47.9), hi], w)
    q = c.r(at(f'U{(228 if s == 1 else 220) + k}.16')); st = [t for t, p, e in c.items('+3V3', o, 3.3, 46.69, 4.1, 48.4)]; [off(t) for t in st if not (abs(P(t.GetStart())[1] - 46.7) < .002 and abs(P(t.GetEnd())[1] - 46.7) < .002)]
    c.T('+3V3', o, [(q[0], 46.7), q], .1)
    # ---- 4. +15 V of U#02, U#03 through C#09, C#11
    c.wipe('+15V', o, -5.2, 69.6, .2, 71.4); ox, oy = -1.02, 70.85; micr = [t for t in b.GetTracks() if t.Type() == VT and short(t.GetNetname()) == '+15V' and t.IsOnLayer(b.GetLayerID(o)) and t.GetWidth(t.TopLayer()) == 250000 and near(c.r(P(t.GetPosition())), (-1.02, 71.03), .02)]; assert len(micr) == 1; off(micr[0])
    pin(f'C{n}11', '2', c.q(0, oy)); micro('+15V', at(f'C{n}11.1'), s == 1); c.wipe('+15V', i, -1.1, 70.9, .1, 74.3)
    c.T('+15V', o, [f'C{n}09.1', (ox, 69.75), f'C{n}11.1'], .4, .4); c.T('+15V', o, [f'C{n}11.1', (-4.65, oy), f'U{n}03.5'], .4, .5); c.T('+15V', i, [f'C{n}11.1', (-.25, oy + .77), f'U{n}04.11'], .2, .4)
    # ---- 5. +15 V of U#05 .. U#07
    c.wipe('+15V', o, 5, 80, 6, 81); c.wipe('+15V', o, -6, 80.7, -4.3, 80.9); c.wipe('+15V', o, -4.4, 80.7, -1.3, 81.6); c.wipe('+15V', o, 5.2, 76.9, 6, 80.9)
    for z, x in (('17', -5.5), ('19', 5.5)): pin(f'C{n}{z}', '1', c.q(x, 80.79))
    pin(f'C{n}15', '1', c.q(-4.31, 80.79)); c.wipe('+15V', o, -4.4, 78.6, -3.5, 80.85); c.T('+15V', o, [f'C{n}15.1', (-4.31, 80.4), (-3.6, 79.69), f'U{n}06.5'], .4, .8)
    c.T('+15V', o, [f'C{n}17.1', f'C{n}15.1'], .4); c.T('+15V', o, [f'C{n}19.1', f'U{n}07.5'], .4)
    c.T('+15V', o, [f'C{n}15.1', (-3.7, 80.79), (-3.7, 81.55), f'U{n}05.11'], .1, .3)
    fb = next(t.GetNetname() for t, p, e in c.items('FB', i, -5.6, 74, 7, 84.5)); c.wipe('FB', i, -5.6, 76.9, 7, 84.5); c.T(fb, i, [(-5.5, 76.96), (-5.5, 77.2), (-5.05, 77.65), (-5.05, 84.4), (5.05, 84.4), (5.05, 77.65), (6.77, 77.65)], .1, .4)
    # ---- 6. ground of R#17
    c.wipe(G, o, 4.9, 69.8, 7.3, 72.2); nt = b.GetFootprints and None; p1 = c.r(at(f'R{n}17.1')); N = next(p for p in fp(f'R{n}17').Pads() if p.GetNumber() == '1').GetNetname()
    for t in list(b.GetTracks()):
        if t.GetNetname() == N and t.Type() != VT and L(t.GetLayer()) == o and any(near(c.r(P(e)), p1, .01) for e in (t.GetStart(), t.GetEnd())): off(t)
    shift(f'R{n}17', s * .16, 0); track(N, o, [at(f'R{n}17.1'), at(f'R{n}16.2')], .2)
    c.T(G, o, [f'R{n}17.2', (c.r(at(f'R{n}17.2'))[0], 70.37), (7.24, 70.37)] + ([(7.24, 69.9)] if (k, s) == (4, 1) else []), .2, .3)
# ---- ground of the 2.8 V bypass: one via on each cell border, straight tracks to both capacitors
def jog(net, l, x, dx, y0, y1):
    """the vertical line of net at x steps dx aside between y0 and y1 (45 degrees); lines of one bundle keep their distance in the steps"""
    t = next(t for t in b.GetTracks() if t.Type() not in (VT, ARC) and t.GetNetname().endswith(net) and L(t.GetLayer()) == l and abs(P(t.GetStart())[0] - x) < .004 and abs(P(t.GetEnd())[0] - x) < .004 and min(P(t.GetStart())[1], P(t.GetEnd())[1]) < y0 and max(P(t.GetStart())[1], P(t.GetEnd())[1]) > y1)
    a, z = sorted((P(t.GetStart()), P(t.GetEnd())), key=lambda q: q[1]); w = mm(t.GetWidth()); n = t.GetNetname(); off(t); d = abs(dx); p = [(x, a[1]), (x, y0), (x + dx, y0 + d), (x + dx, y1 - d), (x, y1), (x, z[1])]; track(n, l, p, w, fit(p, .5))
def redo(net, l, box, pts, w=.1, R=.4): wipe(net, *box, (l,), False); track(net, l, pts, w, fit(pts, R))
B = lambda k: 38.825 + 16 * k; TN = .4142                                                         # B(k): border of cells k and k + 1
D = lambda n: f'Net-(D{n}-K1{{slash}}A2)'; GV = {-1: 22.825, 0: B(0) + .41, 1: B(1) - .415, 2: B(2) - .41, 3: B(3) + .41, 4: B(4) - .035, 5: B(5) - .415, 6: B(6) - .06, 7: 150.825}
q = B(0); redo('I_SLOW8', 'In1.Cu', (q - .1, 44.6, q + 1.8, 62.3), [(q + 1.625, 44.7), (q - .05, 46.375), (q - .05, 62.025), (q + .075, 62.15)], .12)
q = B(1); jog('I_SLOW9', 'In1.Cu', q - .05, .1, 50.7, 52.9)
redo(D(420), 'In6.Cu', (q - 1.2, 42.6, q + .1, 59.3), [(q - 1.079, 42.646), (q + .06, 43.785), (q + .06, 58.265), (q - .875, 59.2)])
q = B(3)
for n, l, x, dx in (('ARM_OK', 'In1.Cu', .085, -.125), ('FAULT_N', 'In1.Cu', -.21, -.125), ('I2C_SCL', 'In4.Cu', .2, -.245), ('SLOT_ID0', 'In4.Cu', -.205, -.245), ('SLOT_ID2', 'In6.Cu', .2, -.245), ('SLOT_ID1', 'In6.Cu', -.155, -.245)):
    e = TN * x; jog(n, l, q + x, dx, 50.6 + e, 52.8 - e)
q = B(4)
for n, x, dx in (('TX5_N', -.185, -.295), ('TX5_P', -.485, -.295), ('TX6_P', .115, .295), ('TX6_N', .415, .295)): e = TN * (abs(x + .035) - .15); jog(n, 'In4.Cu', q + x, dx, 50.6 - e, 52.8 + e)
q = B(5)
for n, x, dx in (('Net-(D510-K1{slash}A2)', -.425, .465), ('I_SLOW13', -.1, .46), ('Net-(D512-K1{slash}A2)', .3, .37)): e = TN * (.3 - x); jog(n, 'In1.Cu', q + x, dx, 50.3 + e, 53.1 - e)
q = B(6); redo('I_SLOW7', 'In6.Cu', (q - 2.3, 45.1, q + .3, 75.5), [(q - 2.175, 45.2), (q - 2.175, 49.3), (q - .925, 50.55), (q + .155, 50.55), (q + .405, 50.8), (q + .405, 52.4), (q + .175, 52.63), (q + .175, 75.4)], .12)
n = 'Net-(U503B-+)'; redo(n, 'In1.Cu', (q - .5, 50.7, q + 1.8, 51.9), [(q - .375, 51.8), (q + 1.1, 51.8), (q + 1.1, 50.85), (q + 1.775, 50.85)], .16)
for k, x in GV.items():
    y = 51.15 if k == 6 else 51.8; fvia(G, (x, y), .4)
    for c in H:
        if (c.k, c.s) in ((k, -1), (k + 1, 1)):                                                   # the capacitor
            u = abs(x - c.ax); p = [at(AMP[c.k, c.s] + '.2'), c.q(-u + 1.35, 51.8), c.q(-u + .7, y), (x, y)] if k == 6 else [at(AMP[c.k, c.s] + '.2'), (x, y)]; track(G, c.o, p, .3, fit(p, .8))
        if (c.k, c.s) in ((k, 1), (k + 1, -1)):                                                   # ground of the range register and its three resistors on this side
            track(G, c.o, [c.q(7.67, y), (x, y)] if k == 6 else [c.q(6.69, 51.8), (x, y)], .2)
fvia(G, (36.9, 48.35), .4); wipe(G, 36.0, 47.1, 36.15, 48.1, ('B.Cu',), False); p = [at('C135.2'), (36.9, 47.15), (36.9, 48.35)]; track(G, 'B.Cu', p, .2, fit(p, .4))
# ---- fast pairs beside the vias of C#17, C#19: each pair as a whole
def lane(net, y0, y1, pts, ax):
    cutn = [t for t in b.GetTracks() if t.Type() != VT and t.GetNetname().endswith(net) and L(t.GetLayer()) == 'In4.Cu' and abs(P(t.GetStart())[0] - ax) < 8 and min(P(t.GetStart())[1], P(t.GetEnd())[1]) >= y0 - .002 and max(P(t.GetStart())[1], P(t.GetEnd())[1]) <= y1 + .002]
    assert cutn, net; n, w = cutn[0].GetNetname(), mm(cutn[0].GetWidth()); [off(t) for t in cutn]; p = [(ax + x, y) for x, y in pts]; track(n, 'In4.Cu', p, w, fit(p, .6))
A4, A5 = 30.825 + 64, 30.825 + 80
lane('TX2_N', 79.72, 83.141, [(5.403, 79.72), (5.403, 79.844), (5.055, 80.192), (5.055, 82.702), (5.494, 83.141)], A4); lane('TX2_P', 79.596, 83.542, [(5.103, 79.596), (5.103, 79.72), (4.755, 80.068), (4.755, 82.825), (5.2, 83.27), (5.2, 83.542)], A4)
lane('TX7_N', 75.435, 83.697, [(-.077, 75.435), (5.055, 80.567), (5.055, 83.51), (5.135, 83.59), (5.135, 83.697)], A5); lane('TX7_P', 75.647, 83.843, [(-.29, 75.647), (4.755, 80.692), (4.755, 83.39), (4.625, 83.52), (4.625, 83.843)], A5)
lane('TRIG_P', 79.72, 83.229, [(-5.405, 79.72), (-5.405, 79.844), (-5.055, 80.194), (-5.055, 82.8), (-5.484, 83.229)], A5); lane('TRIG_N', 79.596, 83.626, [(-5.105, 79.596), (-5.105, 79.72), (-4.755, 80.07), (-4.755, 82.92), (-5.19, 83.355), (-5.19, 83.626)], A5)
T1 = lambda n, l, pts, w=.1, R=.3: track(n, l, [at(p) if isinstance(p, str) else p for p in pts], w, fit([at(p) if isinstance(p, str) else p for p in pts], R))
# ---- grounds of the converters U301, U302: a via in the resistor pad over the ground pad of the clamp diode instead of long inner lines
def box_(n, l, *q): wipe(n, *q, (l,), False)
box_(G, 'F.Cu', 47.2, 43.5, 54.3, 44.9); novia(G, (48.775, 43.55), (49.725, 44.2), (53.625, 44.85)); box_(G, 'In1.Cu', 48.7, 43.5, 54.5, 51.95); T1(G, 'F.Cu', ['R301.1', 'R308.1'], .2); fvia(G, at('R303.1'), .4)
box_(G, 'F.Cu', 119.8, 44.3, 127, 44.8); novia(G, (121.375, 44.5), (124.375, 44.5), (126.425, 44.7)); box_(G, 'In1.Cu', 121.3, 44.4, 127.2, 48.1); T1(G, 'F.Cu', ['R311.1', 'R318.1'], .2); [fvia(G, at(q), .4) for q in ('R315.1', 'R318.1')]
box_(G, 'In6.Cu', 49.2, 44.2, 53.8, 48.1); novia(G, (49.3, 44.258), (51.825, 44.25), (53.775, 44.65)); box_(G, 'B.Cu', 51.7, 44.2, 54.3, 44.7); [micro(G, (x, 44.27)) for x in (51.75, 54.2)]; micro(G, (54.2, 47.38)); T1(G, 'B.Cu', [(54.2, 47.38), 'C262.2'])
T1(G, 'In6.Cu', [(51.75, 44.27), (54.2, 44.27), (54.2, 47.38)])
redo(D(418), 'In6.Cu', (51.35, 43.05, 53.35, 47.2), [(53.3, 43.1), (52.3825, 43.1), (51.375, 44.1075), (51.375, 44.57), (51.9, 45.095), (51.9, 47.15)], .1, .2); redo(D(415), 'In6.Cu', (51.05, 42.9, 52.9, 48.7), [(51.955, 42.995), (51.075, 43.875), (51.075, 46.86), (52.835, 48.62)])
cut('+3V3', 149.3, 46.6, 151, 46.8, 'F.Cu'); track('+3V3', 'F.Cu', [(149.375, 46.7), (150.5, 46.7)], .1); cut('+3V3', 22.7, 46.6, 24.3, 46.8, 'B.Cu'); track('+3V3', 'B.Cu', [(24.275, 46.7), (23.15, 46.7)], .1)
novia(G, (127.375, 44.35)); box_(G, 'In6.Cu', 127.2, 44.3, 127.4, 46.61); box_(G, 'In6.Cu', 124.3, 44.2, 125.69, 46.61); T1(G, 'In6.Cu', ['D512.1', (124.4, 46.62), (126.2, 46.62)]); box_(G, 'In1.Cu', 126.4, 46.4, 127.3, 47.36)
for p in ([(34.4375, 46.7), (34.899, 46.7)],): track('+3V3', 'F.Cu', p, .1)
track('+3V3', 'B.Cu', [(138.751, 46.7), (139.2125, 46.7)], .1)
done(sys.argv[2])
