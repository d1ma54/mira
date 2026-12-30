"""centre_3012.py IN OUT : tracks leave the pads from the centre (30.12.2026, asked by the project manager), found by centre.py, run after the exits scripts.
Channels, all 16 alike: steps from centre to centre at U#06.3 - R#12, U#07.1 - R#18, C#07 - R#11, R#19 and from the converter to R#04, R#06; OUT from the middle of U#04.4, R#09.1 straight down;
slow outputs from the middle of R#18.2. C#04.2 stays slanted: a right angle has no room in 4 channels. Above the channels: C480, C496, D411, D419, C328, C560, R596."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lay import *; import lay
b = load(sys.argv[1]); G = 'GND'; Fc, Bc = 'F.Cu', 'B.Cu'; _n = lay.netof; lay.netof = lambda n: b.FindNet(n) if n.startswith('/') else _n(n); TR = pcbnew.PCB_TRACE_T
def fillet(net, l, C, u, v, r, w):
    """arc of radius r between two perpendicular directions u, v from the corner C"""
    o = pcbnew.PCB_ARC(b); k = r * (1 - .5 ** .5); o.SetStart(V((C[0] + u[0] * r, C[1] + u[1] * r))); o.SetMid(V((C[0] + (u[0] + v[0]) * k, C[1] + (u[1] + v[1]) * k))); o.SetEnd(V((C[0] + v[0] * r, C[1] + v[1] * r)))
    o.SetWidth(round(w * 1e6)); o.SetLayer(b.GetLayerID(l)); o.SetNet(netof(net) if not net.startswith('/') else b.FindNet(net)); b.Add(o); mark(net, C)
def tee(net, l, C, stem, r, w):
    for s in ((1, 0), (-1, 0)) if stem[0] == 0 else ((0, 1), (0, -1)): fillet(net, l, C, stem, s, r, w)
# exact copies of a track or an arc lying on one another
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
D, U, Rt, Lt = (0, 1), (0, -1), (1, 0), (-1, 0)
def tracks(net, l=None): return [t for t in b.GetTracks() if t.Type() != VT and t.GetNetname() == net and (l is None or L(t.GetLayer()) == l)]
def via(net, q):
    h = [t for t in b.GetTracks() if t.Type() == VT and t.GetNetname() == net and near(P(t.GetPosition()), q)]; assert len(h) == 1, (net, q, len(h)); return h[0]
def mvia(net, q, z): v = via(net, q); mark(net, q, z); v.SetPosition(V(z))
def end(net, l, q, z):
    """the end of a track of an inner layer goes from q to z"""
    n = 0
    for t in tracks(net, l):
        if near(P(t.GetStart()), q, .004): t.SetStart(V(z)); n += 1
        elif near(P(t.GetEnd()), q, .004): t.SetEnd(V(z)); n += 1
    assert n == 1, (net, l, q, n)
def drop(net, l, q, z):
    h = [t for t in tracks(net, l) if {near(P(t.GetStart()), q, .004), near(P(t.GetStart()), z, .004)} == {True, False} and min(math.dist(P(t.GetEnd()), q), math.dist(P(t.GetEnd()), z)) < .004]; assert len(h) == 1, (net, l, q, z, len(h)); off(h[0])
# ---- slow output 4 like slow output 5: from the front by a microvia to In1, one through via beside the resistor (was: through via, In6, microvia)
N = next(t.GetNetname() for t in b.GetTracks() if t.GetNetname().endswith('I_SLOW4')); off(via(N, (88.4, 74.3))); off(via(N, (88.0, 75.6))); drop(N, 'In6.Cu', (88.4, 74.3), (88.0, 74.7)); drop(N, 'In6.Cu', (88.0, 74.7), (88.0, 75.6))
end(N, Fc, (88.4, 74.3), (88.4, 73.9)); micro(N, (88.4, 73.9), True); fvia(N, (88.2, 75.55), .4); track(N, 'In1.Cu', [(88.4, 73.9), (88.4, 75.35), (88.2, 75.55)], .12)
for k in range(8):
    for side in (1, -1):
        c = C(k, side); R = lambda n: c.ref('R', n); u3, u4, u6, u7 = (c.ref('U', n) for n in (3, 4, 6, 7)); n = c.net
        OUT, F, FA, SL = n(u4, '4'), n(u6, '3'), n(u7, '1'), n(R(18), '2')
        # ---- outputs of U#06 and U#07: out of the middle of the pin, one step of 0.317 mm on the free piece, into the middle of the resistor
        for net, s0, u, r in ((F, -1, u6 + '.3', R(12) + '.2'), (FA, 1, u7 + '.1', R(18) + '.1')):
            c.wipe(net, min(s0 * 5.45, s0 * 7.3), 74.6, max(s0 * 5.45, s0 * 7.3), 75.05); c.T(net, [u, (s0 * 6.2, 74.683), (s0 * 6.517, 75.0), r], .2, .3)
        # ---- slow output: straight down to C#08.1 and at 45 degrees out of the middle of R#18.2
        l = c.l; pad = R(18) + '.2'; x18, y18 = at(pad); j = c.base - 7; w = .12
        O = {8: (38.9, 75.15), 9: (54.775, 75.3), 10: (70.7, 75.35), 12: (102.9, 75.15), 1: (38.95, 75.35), 2: (54.95, 75.143), 6: (118.95, 75.35)}
        I = {0: (24.2, 75.5), 11: (85.475, 75.5), 14: (133.475, 75.5), 3: (70.85, 75.9), 5: (104.2, 75.55), 13: (118.625, 75.45), 7: (135.0, 75.4), 15: (148.824, 76.0), 4: (88.2, 75.55)}
        lo = O[j][1] if j in O else 75.3; [off(t) for t in tracks(SL, l) if all(abs(z[0] - x18) < 1.3 and lo - .001 < z[1] < 80.85 for z in (P(t.GetStart()), P(t.GetEnd())))]
        track(SL, l, [pad, c.ref('C', 8) + '.1'], w)
        if j in O:
            X, Y = O[j]; q = (X, y18 - abs(X - x18))
            if j != 2: end(SL, l, (X, Y), (X, q[1] - .3)); Y = q[1] - .3
            track(SL, l, [(X, Y), q, pad], w, .5)
        else:
            q = I[j]
            if j == 15: z = (q[0] + y18 - q[1], y18); mvia(SL, q, z); end(SL, 'In4.Cu', q, z); track(SL, l, [pad, z], w)          # the slanted line on In4 goes on to the height of the pad
            else: g = abs(q[0] - x18) - abs(q[1] - y18); sg = 1 if q[0] > x18 else -1; track(SL, l, [pad] + ([(x18 + sg * g, y18), q] if g > 0 else [(q[0], y18 - abs(q[0] - x18)), q]), w)
        # ---- C#07 to R#11 and R#19: square steps from centre to centre
        c7 = c.ref('C', 7); c.wipe(OUT, -5.52, 71.28, -4.18, 71.64); c.wipe(F, -5.52, 72.62, -4.19, 72.96)
        for net, a, e in ((OUT, R(11) + '.1', c7 + '.1'), (F, R(19) + '.2', c7 + '.2')): c.T(net, [a, (-4.81, at(a)[1]), (-4.81, at(e)[1]), e], .2, .154)
        # ---- outputs of the converter: equal steps to both sides
        IB, IA = n(R(4), '1'), n(R(6), '1'); xb, xa = c.r(at(R(4) + '.1'))[0], c.r(at(R(6) + '.1'))[0]; pb, pa = c.r(at(c.ref('U', 1) + '.21')), c.r(at(c.ref('U', 1) + '.22')); y3 = 65.955
        if n(c.ref('U', 1), '21') != IB: pb, pa = pa, pb
        c.wipe(IB, -6.4, 63.9, 0, 66.6); c.wipe(IA, 0, 63.95, .8, 66.6)
        for net, p, x, r in ((IB, pb, xb, R(4)), (IA, pa, xa, R(6))): c.T(net, [p, (p[0], 65.15), (x, 65.15 + abs(x - p[0])), r + '.1'], .1, .2)
        c.T(IB, [R(3) + '.1', (-6.27, y3), (xb, y3)], .1, .155); c.fil(IB, (xb, y3), U, Lt, .25, .1); c.fil(IB, (xb, y3), D, Lt, .25, .1)
        # ---- OUT from the middle of U#04.4; R#09.1 straight down to U#04.5
        c.wipe(OUT, .745, 72.0, 4.0, 77.35); c.T(OUT, [f'{u4}.4', (2.735, 77.157), (2.735, 74.1), (3.15, 73.685), (3.15, 72.09), R(16) + '.1'], .2, .4)
        d4 = n(u4, '5'); c5 = c.ref('C', 5); c.wipe(d4, 1.35, 72.9, 2.4, 76.5); c.T(d4, [f'{c5}.1', R(9) + '.1'], .3, 0); c.T(d4, [R(9) + '.1', (2.325, 76.45), f'{u4}.5'], .2, .3)
# ---- the layer change of slow output 5 further from the new step at U#06.3 (0.5 mm to the feedback)
N = next(t.GetNetname() for t in b.GetTracks() if t.GetNetname().endswith('I_SLOW5')); mvia(N, (104.4, 74.25), (104.4, 73.9)); end(N, Fc, (104.4, 74.25), (104.4, 73.9)); end(N, 'In1.Cu', (104.4, 74.25), (104.4, 73.9))
# ---- pin 10 of U401: a step to the middle of C480.2, the branch leaves from there
N = 'Net-(U401-CLK+)'; cut(N, 64.9, 41.9, 65.9, 43.8, Fc); track(N, Fc, ['U401.10', (64.95, 42.55), (65.08, 42.68), 'C480.2'], .1, .15); track(N, Fc, [(65.08, 43.25), (65.868, 43.25)], .1); fillet(N, Fc, (65.08, 43.25), U, Rt, .25, .1); fillet(N, Fc, (65.08, 43.25), D, Rt, .25, .1)
# ---- C496: the microvia into the pad, no stub beside it
N = 'Net-(U403A-+)'; cut(N, 42.4, 34.2, 43.0, 35.1, Bc); z = at('C496.1'); mvia(N, (42.475, 34.45), z); drop(N, 'In6.Cu', (42.475, 34.45), (41.982, 34.45)); track(N, 'In6.Cu', [(41.982, 34.45), (42.8, 34.45), z], .16, .2); track(N, Bc, [(42.975, 35.05), z], .16)
# ---- D411.3, D419.3, R596.2: the via in line with the pad
N = 'Net-(D411-K1{slash}A2)'; cut(N, 51.0, 38.7, 51.3, 39.48, Bc); mvia(N, (51.25, 38.8), (51.1, 38.8)); end(N, 'In6.Cu', (51.25, 38.8), (51.1, 38.8)); track(N, Bc, [(51.1, 38.8), 'D411.3'], .1)
N = 'Net-(D419-K1{slash}A2)'; cut(N, 45.4, 31.1, 45.6, 32.4, Bc); mvia(N, (45.55, 32.35), (45.46, 32.37)); track(N, 'In1.Cu', [(45.55, 32.35), (45.46, 32.37)], .1); track(N, Bc, [(45.46, 32.37), 'D419.3'], .1)
N = 'Net-(U503B-+)'; cut(N, 132.5, 37.4, 132.8, 38.0, Bc); mvia(N, (132.7, 37.95), (132.58, 37.95)); end(N, 'In1.Cu', (132.7, 37.95), (132.58, 38.07)); track(N, 'In1.Cu', [(132.58, 38.07), (132.58, 37.95)], .16); track(N, Bc, [(132.58, 37.95), 'R596.2'], .16)
# ---- C328 in line with D510.1
q = at('C328.2'); cut(G, 126.8, 44.3, 127.9, 44.4, Bc); y = at('D510.1')[1]; ends = [(t, s) for t in b.GetTracks() if t.Type() == TR and L(t.GetLayer()) == Bc for s in (0, 1) for p in ('C328.1', 'C328.2') if near(P(t.GetEnd() if s else t.GetStart()), at(p), .02) and t.GetNetname() in (G, '/Precise ADCs/AVCC_B')]
shift('C328', 0, y - q[1]); print('C328 ends', len(ends))
for t, s in ends: e = P(t.GetEnd() if s else t.GetStart()); assert abs(t.GetStart().x - t.GetEnd().x) < 2e4, 'not vertical'; (t.SetEnd if s else t.SetStart)(V((e[0], e[1] + y - q[1])))
track(G, Bc, ['D510.1', 'C328.2'], .1)
# ---- C560.1: down in the middle of the pad (C564.1 stays: the microvia of SB_SYNC stands below the line, the via of D517 above it)
N = 'Net-(D510-K2)'; [off(t) for t in tracks(N, Bc) if all(113.95 < z[0] < 115.5 and 40.0 < z[1] < 41.0 for z in (P(t.GetStart()), P(t.GetEnd())))]; track(N, Bc, [(113.96, 40.1), (115.44, 40.1), (115.44, 40.962)], .32, .25)
done(sys.argv[2])
