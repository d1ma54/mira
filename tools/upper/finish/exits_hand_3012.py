#!/usr/bin/env python3
"""exits_hand_3012.py IN OUT : straight pad exits drawn by hand (30.12.2026, asked by the project manager), run between exits_3012.py and exits2_3012.py.
Channels, all 16 alike: C#14 0.16 mm down with its ground bar and vias, C#16 0.2 mm outward, square steps at R#15, R#16, +15 V into C#15 with right angles, ground bar of U#01 pins 15, 16.
2.8 V amplifiers: the bypass capacitor 0.2 mm further out, so that the step from pin 8 has straight ends. Above the channels: trunk of the clean 2.5 V, L102, C597, C560, inputs of U502, pins 1, 48, 59 of U401, C517, U302.22."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lay import *; import lay
b = load(sys.argv[1]); G = 'GND'; Fc, Bc = 'F.Cu', 'B.Cu'; _n = lay.netof; lay.netof = lambda n: b.FindNet(n) if n.startswith('/') else _n(n)
def fillet(net, l, C, u, v, r, w):
    """arc of radius r between two perpendicular directions u, v from the corner C"""
    o = pcbnew.PCB_ARC(b); k = r * (1 - .5 ** .5); o.SetStart(V((C[0] + u[0] * r, C[1] + u[1] * r))); o.SetMid(V((C[0] + (u[0] + v[0]) * k, C[1] + (u[1] + v[1]) * k))); o.SetEnd(V((C[0] + v[0] * r, C[1] + v[1] * r)))
    o.SetWidth(round(w * 1e6)); o.SetLayer(b.GetLayerID(l)); o.SetNet(netof(net) if not net.startswith('/') else b.FindNet(net)); b.Add(o); mark(net, C)
def tee(net, l, C, stem, r, w):
    for s in ((1, 0), (-1, 0)) if stem[0] == 0 else ((0, 1), (0, -1)): fillet(net, l, C, stem, s, r, w)
# exact copies of a track or an arc lying on one another
seen = set()
for t in list(b.GetTracks()):
    if t.Type() == VT: continue
    k = (t.GetNetCode(), t.GetLayer(), t.GetWidth(), t.Type(), *sorted([(round(q.x / 1e3), round(q.y / 1e3)) for q in (t.GetStart(), t.GetEnd())]))
    if k in seen: b.Remove(t); KEEP.append(t)
    seen.add(k)
class C:
    def __init__(s, k, side): s.k, s.s, s.ax = k, side, 30.825 + 16 * k; s.l = Fc if side == 1 else Bc; s.base = (15 if side == 1 else 7) + k
    def q(s, x, y): return (s.ax + s.s * x, y)
    def r(s, p): return (s.s * (p[0] - s.ax), p[1])
    def ref(s, a, n): return f'{a}{s.base * 100 + n}' if s.base >= 10 else f'{a}{s.base}{n:02d}'
    def T(s, n, pts, w, R): track(n, s.l, [at(p) if isinstance(p, str) else s.q(*p) for p in pts], w, R)
    def wipe(s, n, x0, y0, x1, y1):
        k = 0
        for t in list(b.GetTracks()):
            if t.Type() == VT or t.GetNetname() != n or L(t.GetLayer()) != s.l: continue
            if all(x0 <= z[0] <= x1 and y0 <= z[1] <= y1 for z in (s.r(P(t.GetStart())), s.r(P(t.GetEnd())))): off(t); k += 1
        assert k, (s.k, s.s, n, x0, y0)
    def fil(s, n, c, u, v, r, w): fillet(n, s.l, s.q(*c), (u[0] * s.s, u[1]), (v[0] * s.s, v[1]), r, w)
    def net(s, ref, p): return next(x.GetNetname() for x in fp(ref).Pads() if x.GetNumber() == p)
D, U, Rt, Lt = (0, 1), (0, -1), (1, 0), (-1, 0); moved = set()
for k in range(8):
    for side in (1, -1):
        c = C(k, side); c14, c15, c16 = c.ref('C', 14), c.ref('C', 15), c.ref('C', 16); u4, u5, u6, u7 = (c.ref('U', n) for n in (4, 5, 6, 7)); M, PL = '-15V', '+15V'
        # ---- C#14 in the middle between the two switches, steps of 0.26 mm with a straight piece at both ends
        c.wipe(G, -1.9, 77, 2.85, 81.2); c.wipe(M, -1.7, 77.1, -.2, 78.5); shift(c14, 0, .144)
        for x, y, dx, dy, n in ((1.5, 78.36, -.1, .144, M), (-1.5, 78.36, .1, .144, M), (1.75, 79.05, 0, .0745, G), (-1.75, 79.05, 0, .0745, G)):
            if (k, x, y) in moved: continue
            moved.add((k, x, y)); q = c.q(x, y); h = [t for t in b.GetTracks() if t.Type() == VT and t.GetNetname() == n and near(P(t.GetPosition()), q)]; assert len(h) == 1, (k, side, x, y, len(h)); mark(n, q); h[0].SetPosition(V(c.q(x + dx, y + dy))); mark(n, c.q(x + dx, y + dy))
        yb = 79.1245; ye = 78.008
        for n, x0, x1, pin, cap in ((M, -.25, -.51, f'{u4}.2', f'{c14}.2'), (G, .25, .51, f'{u4}.3', f'{c14}.1')): c.T(n, [pin, (x0, ye - .26), (x1, ye), cap], .2, .18)
        c.T(M, [(-1.4, 78.504), f'{c14}.2'], .4, 0)
        c.T(G, [f'{c14}.1', (.51, yb)], .2, 0); c.T(G, [(-1.75, yb), (2.84, yb), (2.84, 80.8)], .2, .4)
        for x, p in ((-.75, f'{u5}.8'), (.25, f'{u5}.6')): c.T(G, [p, (x, yb)], .2, 0); c.fil(G, (x, yb), D, Lt, .2, .2); c.fil(G, (x, yb), D, Rt, .2, .2)
        c.fil(G, (.51, yb), U, Lt, .185, .2); c.fil(G, (.51, yb), U, Rt, .185, .2)
        # ---- C#16 outward: room for the steps from pins 2 and 3
        c.wipe(M, 1.4, 81.5, 4.0, 83.1); shift(c16, .2 * side, 0); xe = 1.87
        for n, y0, y1, pin, cap in ((G, 81.05, 80.8, f'{u5}.3', f'{c16}.1'), (M, 81.55, 81.82, f'{u5}.2', f'{c16}.2')): xs = xe + .19; c.T(n, [pin, (xs, y0), (xs + abs(y1 - y0), y1), cap], .2, .2)
        c.T(M, [f'{c16}.2', (2.84, 83.0), (3.9, 83.0)], .4, .8)
        if not any(near(P(t.GetStart()), c.q(.25, 81.55)) or near(P(t.GetEnd()), c.q(.25, 81.55)) for t in b.GetTracks() if t.GetNetname() == M and L(t.GetLayer()) == c.l and t.GetLength() > 8e5): c.T(M, [(.25, 81.55), f'{u5}.2'], .2, 0)
        # ---- +15 V: U#06 -> C#15 and C#15 -> U#05.11 with right angles
        c.wipe(PL, -4.35, 76.9, -3.55, 80.8); c.wipe(PL, -4.35, 80.7, -2.35, 81.4)
        c.T(PL, [f'{u6}.5', (-3.6, 80.0), (-4.31, 80.0), f'{c15}.1'], .4, .35); c.T(PL, [f'{c15}.1', (-3.69, 80.79), (-3.69, 81.375), (-2.405, 81.375)], .2, [.2, .3])
        # ---- square steps between the input resistors and U#07
        r15, r16 = c.ref('R', 15), c.ref('R', 16); n1, n3 = c.net(u7, '1'), c.net(u7, '3')
        for n, x0, x1, pin, a in ((n3, 3.97, 3.6, f'{u7}.3', f'{r16}.2'), (n1, 6.15, 5.5, f'{u7}.1', f'{r15}.2')):
            c.wipe(n, min(x0, x1) - .02, 73.1, max(x0, x1) + .02, 74.69); c.T(n, [a, (x0, 73.7), (x1, 73.7), pin], .2, min(.2, abs(x0 - x1) / 2 - .001))
        # ---- ground of pins 15 and 16 of the converter
        u1 = c.ref('U', 1)
        if (k, side) != (4, -1):
            v = c.r(min((P(t.GetPosition()) for t in b.GetTracks() if t.Type() == VT and t.GetNetname() == G), key=lambda p: math.dist(p, c.q(-4.595, 65.49)))); c.wipe(G, -4.7, 63.9, -3.4, 65.6); p15, p16 = c.r(at(u1 + '.15')), c.r(at(u1 + '.16')); y = 65.0125
            c.T(G, [p16, (p16[0], y), (v[0], y), v], .2, [.18, .195]); c.T(G, [p15, (p15[0], y)], .2, 0); c.fil(G, (p15[0], y), U, Lt, .17, .2); c.fil(G, (p15[0], y), U, Rt, .17, .2)
        else:          # this ground bar goes on to a via far to the side: only the arcs change
            c.wipe(G, -4.7, 63.9, -3.4, 65.0); p15, p16 = c.r(at(u1 + '.15')), c.r(at(u1 + '.16')); y = 64.98; [off(t) for t in list(b.GetTracks()) if t.Type() != VT and t.GetNetname() == G and L(t.GetLayer()) == Bc and near(P(t.GetEnd()), (101.915, y)) and near(P(t.GetStart()), (98.6, y), .3)]
            c.T(G, [p16, (p16[0], y), c.r((101.915, y))], .2, .15); c.T(G, [p15, (p15[0], y)], .2, 0); c.fil(G, (p15[0], y), U, Lt, .15, .2); c.fil(G, (p15[0], y), U, Rt, .15, .2)
        # ---- 2.8 V amplifier: step to the capacitor with straight ends, square step at pin 6
        for f in b.GetFootprints():
            if f.GetReference()[0] == 'C' and f.IsFlipped() == (side == -1) and {short(p.GetNetname()) for p in f.Pads()} >= {'+2V8', G} and math.dist(c.r(at(f.GetReference() + '.1')), (-4.03, 51.8)) < .06: cap = f.GetReference(); break
        else: sys.exit(f'no capacitor {k} {side}')
        x1, x2 = c.r(at(cap + '.1'))[0], c.r(at(cap + '.2'))[0]; s = 1 if x2 > x1 else -1; am = next(f for f in b.GetFootprints() if f.GetReference()[0] == 'U' and f.IsFlipped() == (side == -1) and any(p.GetNumber() == '8' and p.GetNetname().endswith('+2V8') and abs(P(p.GetPosition())[1] - 51.475) < .01 and .5 < abs(P(p.GetPosition())[0] - at(cap + '.1')[0]) < 2 for p in f.Pads())).GetReference(); y8 = at(am + '.8')[1]
        box = sorted((c.r(at(am + '.8'))[0], x1)); c.wipe('+2V8', box[0] - .01, 51.3, box[1] + .01, 51.95); far = [(t, z) for t in b.GetTracks() if t.Type() == TR_ and t.GetNetname() == G and L(t.GetLayer()) == c.l for z in (P(t.GetStart()), P(t.GetEnd())) if near(z, at(cap + '.2'), .03)] if (TR_ := pcbnew.PCB_TRACE_T) else None
        assert len(far) == 1, (cap, len(far)); t, z = far[0]; o = P(t.GetEnd()) if z == P(t.GetStart()) else P(t.GetStart()); w = t.GetWidth() / 1e6; off(t); d = .2 * s; shift(cap, d * side, 0); xa = c.r(at(am + '.8'))[0] + s * .81; j = 51.8 - y8; xb = xa + s * (.1 + .26 * .4142); c.T('+2V8', [am + '.8', (xb, y8), (xb + s * j, 51.8), cap + '.1'], .32, .255)
        c.T(G, [cap + '.2', c.r(o)], w, 0)
        n6 = c.net(am, '6'); r1 = min((p for p in b.GetPads() if p.GetNetname() == n6 and p.GetParentFootprint().GetReference()[0] == 'R' and p.GetNumber() == '1'), key=lambda p: math.dist(P(p.GetPosition()), at(am + '.6'))); a, e = at(am + '.6'), P(r1.GetPosition())
        for t in list(b.GetTracks()):
            if t.Type() != VT and t.GetNetname() == n6 and L(t.GetLayer()) == c.l and all(min(a[0], e[0]) - .01 <= q[0] <= max(a[0], e[0]) + .01 and 49.85 < q[1] < 50.2 for q in (P(t.GetStart()), P(t.GetEnd()))): off(t)
        sg = 1 if e[0] > a[0] else -1; xm = (a[0] + sg * .81 + e[0] - sg * .21) / 2; track(n6, c.l, [a, (xm, a[1]), (xm, e[1]), e], .1, .13)
# ---- clean 2.5 V: out of the middle of C210 to the right, then down
N, W = 'Net-(C210-Pad1)', .32
for t in list(b.GetTracks()):
    if t.GetNetname() == N and t.Type() != VT and max(t.GetStart().y, t.GetEnd().y) < 30.25e6 and max(t.GetStart().x, t.GetEnd().x) > 82.3e6 or t.GetNetname() == N and t.Type() == ARC and abs(t.GetRadius() - 5e5) < 2e3 and 29.6e6 < t.GetMid().y < 30.25e6 and 82.2e6 < t.GetMid().x < 83.5e6: off(t)
X, Y, r = 83.1, 30.2, .5; track(N, Bc, ['C210.1', (X, 25.14), (X, Y)], W, .5); track(N, Bc, [(81.95, Y), (85.7, Y)], W); tee(N, Bc, (X, Y), U, r, W)
# ---- 1.8 V: straight up out of L102, then to the right
cut('+1V8', 31.7, 40.6, 33.71, 43.0, Bc)
for t in list(b.GetTracks()):
    if t.Type() == pcbnew.PCB_TRACE_T and t.GetNetname() == '+1V8' and L(t.GetLayer()) == Bc and abs(P(t.GetStart())[0] - 33.7) < .005 and abs(P(t.GetEnd())[0] - 33.7) < .005: a, e = sorted((P(t.GetStart()), P(t.GetEnd())), key=lambda q: q[1]); off(t); track('+1V8', Bc, ['L102.2', (31.785, 40.5), (33.7, 40.5), a], W, .45)
# ---- R597, C597 0.2 mm up: room for the step from pin 8 of U502
gnd = [t for t in b.GetTracks() if t.Type() != VT and t.GetNetname() == G and L(t.GetLayer()) == Bc and all(133.9 < P(q)[0] < 135.6 and 30 < P(q)[1] < 31.2 for q in (t.GetStart(), t.GetEnd()))]; [off(t) for t in gnd]
v = min((P(t.GetPosition()) for t in b.GetTracks() if t.Type() == VT and t.GetNetname() == G), key=lambda p: math.dist(p, (135.2, 30.76))); cut('+2V8', 133.1, 30.1, 133.6, 31.75, Bc); shift('C597', 0, -.2); shift('R597', 0, -.2)
track('+2V8', Bc, ['U502.8', (133.22, 30.67), (133.48, 30.41), 'C597.1'], W, .3); track(G, Bc, ['C597.2', (at('C597.2')[0], v[1]), v], .2, .3)
track('Net-(U502B--)', Bc, ['R597.1', (132.56, 30.3)], .16); cut('Net-(U503A-+)', 131.4, 30.1, 132.0, 30.6, Bc); track('Net-(U503A-+)', Bc, ['R597.2', (131.5, 29.95), (131.5, 30.55)], .16, .11)
# ---- inputs of U502: R594, R595, C595
cut('Net-(U503B-+)', 128.3, 30.9, 128.95, 33.25, Bc); track('Net-(U503B-+)', Bc, ['R594.1', (128.35, 30.995), (128.35, 33.175), 'C595.1'], .16, .2)
cut('Net-(U502B-+)', 128.8, 30.9, 131.3, 32.2, Bc); track('Net-(U502B-+)', Bc, ['R595.1', (128.875, 31.54), (129.515, 31.54), 'R594.2'], .16, .2); track('Net-(U502B-+)', Bc, ['R594.2', (130.4, 30.995), (130.4, 31.7125), 'U502.5'], .16, .35)
# ---- R494: the same on the left side
N = 'Net-(U403B-+)'; cut(N, 42.4, 30.95, 43.4, 33.25, Bc); track(N, Bc, ['R494.1', (42.48, 31.0), (42.48, 33.17), 'C495.1'], .1, .19); track(N, Bc, ['R494.1', (42.98, 31.5), (43.39, 31.5)], .1, .2)
N = 'Net-(U402B-+)'; cut(N, 43.5, 30.9, 44.1, 31.3, Bc); track(N, Bc, ['R494.2', (44.05, 31.0), (44.05, 31.2)], .16, .115)
# ---- C560
N = 'Net-(D510-K2)'; cut(N, 113.85, 40.1, 115.5, 41.0, Bc); cut(G, 115.2, 37.7, 115.8, 39.2, Bc)
for t in list(b.GetTracks()):
    if t.Type() == pcbnew.PCB_TRACE_T and t.GetNetname() == G and L(t.GetLayer()) == Bc and abs(P(t.GetStart())[1] - 38.55) < .01 and abs(P(t.GetEnd())[1] - 38.55) < .01 and 112 < P(t.GetStart())[0] < 116: off(t)
track(N, Bc, ['C564.1', (113.96, 40.1), (115.3, 40.1), (115.3, 40.9625)], W, [0, .25]); track(N, Bc, ['C564.1', 'C567.1'], W)
y = 38.421; track(G, Bc, ['C590.2', (115.76, y), (112.25, y)], .3, .25); xs = 114.38; track(G, Bc, ['C560.2', (xs, 39.1375), (xs, y)], .3, .27); tee(G, Bc, (xs, y), D, .3, .3)
# ---- U401: bars in one straight line into pins 1 and 48, square corner at pin 59; C460 fed through its side; no arc into D414.1
N = 'Net-(D410-K2)'; X = 60.505
cut(N, 59.7, 38.7, 60.56, 41.98, Fc); track(N, Fc, ['U401.59', (X, 38.75), (X, 41.9375)], .2, .209); track(N, Fc, ['U401.62', (X, 40.25)], .2); tee(N, Fc, (X, 40.25), Lt, .2, .2)
cut(N, 60.4, 33.0, 60.75, 33.85, Fc); track(N, Fc, [(X, 33.0625), (X, 33.8), (60.705, 33.8)], .2, .2)
cut(G, 57.9, 38.5, 58.55, 39.3, Bc)
for t in list(b.GetTracks()):
    if t.GetNetname() == G and L(t.GetLayer()) == Bc and t.Type() != VT:
        a, e = P(t.GetStart()), P(t.GetEnd())
        if t.Type() == ARC and near(P(t.GetStart()), (56.75, 38.649), .02) or t.Type() == ARC and near(P(t.GetEnd()), (56.75, 38.649), .02): off(t)
        elif abs(a[1] - 38.7) < .005 and abs(e[1] - 38.7) < .005 and max(a[0], e[0]) > 61.3: off(t)
if not any(t.GetNetname() == G and L(t.GetLayer()) == Bc and t.Type() != VT and {round(P(t.GetStart())[0], 2), round(P(t.GetEnd())[0], 2)} == {58.2, 56.75} for t in b.GetTracks()): track(G, Bc, ['C460.2', (56.75, 39.225)], .3)
track(G, Bc, ['C460.2', (59.27, 39.225), (59.27, 38.7), (61.4, 38.7)], .3, .26)
# ---- resistors at the pins of U401: R483 square step, R487 one straight line
N = 'Net-(U401-SDIO{slash}DFS)'
for n, x0, y0, x1, y1 in ((N, 64.9, 31.8, 65.8, 33.1), ('Net-(U401-PDWN)', 63.9, 31.8, 64.2, 33.1)): cut(n, x0, y0, x1, y1, Fc)
track(N, Fc, ['U401.39', (64.95, 32.35), (65.7, 32.35), 'R483.1'], .1, .17); track('Net-(U401-PDWN)', Fc, ['U401.41', (63.95, 31.87)], .1)
# ---- C517: the joint in the middle between the pin and the capacitor
N = 'Net-(D514-K1{slash}A2)'; cut(N, 113.85, 41.2, 115.1, 42.25, Fc); cut(N, 114.6, 41.3, 116.15, 43.45, Fc) if any(near(P(t.GetStart()), (114.896, 42.196)) or near(P(t.GetEnd()), (114.896, 42.196)) for t in b.GetTracks()) else 0
track(N, Fc, ['U501.49', (115.05, 41.25)], .1); track(N, Fc, [(114.6, 41.25), (114.6, 41.9), (116.1, 43.4)], .1, .4); tee(N, Fc, (114.6, 41.25), D, .15, .1)
# ---- U302.22: the ground via straight above the pin
for t in list(b.GetTracks()):
    if t.GetNetname() == G and L(t.GetLayer()) == Fc and t.Type() != VT and all(124.38 < P(q)[0] < 124.7 and 29.5 < P(q)[1] < 31.05 for q in (t.GetStart(), t.GetEnd())): off(t)
track(G, Fc, ['U302.22', (124.4, 29.74), (124.54, 29.6)], .2, .15)
# ---- C307: the ground leaves through the side of the pad; +analog supply goes straight at 45 degrees into the middle of the pad
cut(G, 56.2, 42.9, 56.76, 43.26, Bc); track(G, Bc, ['C307.2', (56.75, 43.25), (56.75, 42.85)], .3, .16)
cut('AVCC_A', 54.8, 40.4, 55.2, 43.26, Bc); track('AVCC_A', Bc, [(54.825, 40.45), (54.825, 42.885), 'C307.1'], .4, .14)
# ---- U401 pin 2: from the middle of its via
N = 'Net-(D422-K1{slash}A2)'; cut(N, 59.1, 42.1, 61.0, 43.05, Fc); track(N, Fc, ['U401.2', (60.95, 42.438)], .1); track(N, Fc, [(60.95, 42.438), (60.388, 43.0), (59.963, 43.0), (59.163, 42.2)], .1, .5)
# ---- filters of the converter bus: both slanted runs 0.1 mm further from the array
N = 'DAC_A0_F'; cut(N, 83.0, 44.4, 84.1, 45.6, Bc); track(N, Bc, ['RN205.4', (83.025, 45.32), (83.895, 44.45), (84.025, 44.45)], .1, [.07, .07])
N = 'DAC_A1_F'; cut(N, 82.6, 44.4, 83.3, 45.6, Bc); track(N, Bc, ['RN205.3', (82.625, 45.29), (83.225, 44.69), (83.225, 44.45)], .1, [.12, .3])
# ---- U501 pins 38, 39: straight out of the pins, then slanted
N = 'Net-(U501-SCLK{slash}DTP)'; cut(N, 107.0, 41.9, 108.3, 43.2, Fc); track(N, Fc, ['U501.38', (108.2, 42.52), (108.08, 42.64), (107.59, 42.64), 'R581.1'], .1, [.07, .07, .3])
N = 'Net-(U501-SDIO{slash}DFS)'; cut(N, 107.9, 41.9, 108.75, 43.2, Fc); track(N, Fc, ['U501.39', (108.7, 42.51), (108.08, 43.13), 'R583.1'], .1, [.07])
# ---- no room for a straight piece between the pad and the neighbour's via: the track leaves the pad slanted, in one straight line, without an arc on the edge
def slant(net, l, C):
    """C: corner of the turn at the edge of the pad. The arc goes, both pieces end at C"""
    I = [t for t in b.GetTracks() if t.Type() != VT and t.GetNetname() == b.FindNet(net).GetNetname() if L(t.GetLayer()) == l] if net.startswith('/') else [t for t in b.GetTracks() if t.Type() != VT and short(t.GetNetname()) == net and L(t.GetLayer()) == l]
    A = [t for t in I if t.Type() == ARC and math.dist(P(t.GetMid()), C) < .12]; assert len(A) == 1, (net, C, len(A)); a = A[0]; ends = (P(a.GetStart()), P(a.GetEnd())); w = a.GetWidth() / 1e6
    for z in ends:
        k = [t for t in I if t is not a and t.Type() != ARC and min(math.dist(P(t.GetStart()), z), math.dist(P(t.GetEnd()), z)) < .003]
        q = C
        track(net, l, [z, q], w)
    off(a)
for n, l, C in (('PA_CONVST', Fc, (56.928, 36.45)), ('TX0_N', Fc, (98.3, 85.785)), (G, Fc, (101.7, 85.845)), ('RX0_N', Fc, (103.4, 85.785)), (G, Fc, (106.8, 85.845)), ('TX5_N', Fc, (108.5, 85.785)), (G, Fc, (116.15, 85.73)), (G, Fc, (117.85, 85.8)),
                (G, Fc, (124.65, 85.8)), ('Net-(J201-TMS)', Fc, (77.55, 24.89))): slant(n, l, C)
# ---- RN207.1: first out to the left, then slanted
N = 'DAC_A13_F'; cut(N, 99.1, 43.2, 99.5, 43.5, Bc); h = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and short(t.GetNetname()) == N and L(t.GetLayer()) == Bc and min(math.dist(P(z), (99.129, 43.3)) for z in (t.GetStart(), t.GetEnd())) < .003]; assert len(h) == 1; t = h[0]
t.SetEnd(V((98.9, 43.3))) if near(P(t.GetEnd()), (99.129, 43.3)) else t.SetStart(V((98.9, 43.3))); track(N, Bc, ['RN207.1', (99.23, 43.475), (99.055, 43.3), (98.9, 43.3)], .1, .15)
# ---- a bar gets a node where the arcs of a joint touch it (else KiCad calls three of them loose)
def node(net, l, q):
    for t in list(b.GetTracks()):
        if t.Type() != pcbnew.PCB_TRACE_T or t.GetNetname() != net or L(t.GetLayer()) != l: continue
        a, e = P(t.GetStart()), P(t.GetEnd()); m = math.dist(a, e)
        if m < .01 or min(math.dist(a, q), math.dist(e, q)) < .01: continue
        k = ((q[0] - a[0]) * (e[0] - a[0]) + (q[1] - a[1]) * (e[1] - a[1])) / m / m; h = (a[0] + k * (e[0] - a[0]), a[1] + k * (e[1] - a[1]))
        if 0 < k < 1 and math.dist(h, q) < .002: n = pcbnew.PCB_TRACK(b); n.SetStart(V(h)); n.SetEnd(V(e)); n.SetWidth(t.GetWidth()); n.SetLayer(t.GetLayer()); n.SetNet(t.GetNet()); b.Add(n); t.SetEnd(V(h))
for q in ((52.15, 33.744), (49.7, 33.744), (47.25, 33.744), (50.45, 43.405), (48.0, 40.36), (50.45, 40.36)):
    for t in list(b.GetTracks()):
        if t.Type() == ARC and t.GetNetname() == 'Net-(D410-K2)' and L(t.GetLayer()) == Bc and math.dist(P(t.GetMid()), q) < .3: node('Net-(D410-K2)', Bc, P(t.GetStart())); node('Net-(D410-K2)', Bc, P(t.GetEnd()))
# ---- ground bars of U301, U302: the smaller arcs of their joints uncover the square corners at both ends, so these get an arc too
def corner(net, l, C, R):
    T = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and t.GetNetname() == net and L(t.GetLayer()) == l and min(math.dist(P(t.GetStart()), C), math.dist(P(t.GetEnd()), C)) < .003]; assert len(T) == 2, (C, len(T)); z = []
    for t in T:
        st = math.dist(P(t.GetStart()), C) < .003; o = P(t.GetEnd() if st else t.GetStart()); m = math.dist(o, C); q = (C[0] + (o[0] - C[0]) / m * R, C[1] + (o[1] - C[1]) / m * R); z.append(q); (t.SetStart if st else t.SetEnd)(V(q))
    k = (z[0][0] + z[1][0] - C[0], z[0][1] + z[1][1] - C[1]); d = math.dist(k, C); a = pcbnew.PCB_ARC(b); a.SetStart(V(z[0])); a.SetEnd(V(z[1])); a.SetMid(V((k[0] + (C[0] - k[0]) / d * R, k[1] + (C[1] - k[1]) / d * R)))
    a.SetWidth(T[0].GetWidth()); a.SetLayer(T[0].GetLayer()); a.SetNet(T[0].GetNet()); b.Add(a)
for x in (45.975, 118.625):
    for y in (36.45, 39.95): corner('GND', Fc, (x, y), .2)
done(sys.argv[2])
