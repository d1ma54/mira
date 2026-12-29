#!/usr/bin/env python3
"""fast_adc_2912.py IN OUT : supply and ground of the fast converters U401, U501 (29.12.2026, asked by the project manager).
Ground: every capacitor has its own straight line into the pad under the chip, no wide tongues, no diagonals. Supply 1.8 V: the pins with a capacitor get one through via in pin and pad
(new: pins 12, 14, 35 of U401, 35, 42 of U501), the pins between them hang on straight bars instead of loops. C463, C467, C563, C567 stand next to C461, C464, C561, C564 as one block; C460, C468 turned,
so that pad 1 looks at the line. The DAC clocks on In6 step aside for the new vias in one straight piece; CONVST and SA_CSB_N on In1 are straight as well."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lay import *; import lay
b = load(sys.argv[1]); ALL = ('F.Cu', 'B.Cu', 'In1.Cu', 'In4.Cu', 'In6.Cu'); G = 'GND'; X = lambda n: f'Net-(D{n}-K1{{slash}}A2)'
def fit(pts, R):
    o = []
    for i in range(1, len(pts) - 1):
        a, m, c = pts[i-1:i+2]; u, v = math.dist(a, m), math.dist(m, c); k = max(-1, min(1, ((m[0]-a[0])*(c[0]-m[0]) + (m[1]-a[1])*(c[1]-m[1])) / u / v)); t = math.tan(math.acos(k) / 2); r = min(R, .48 * min(u, v) / t) if t > .01 else 0; o.append(round(r, 3) if r > .02 else 0)
    return o
def T(n, lay, pts, w=.1, R=.3): pts = [at(q) if isinstance(q, str) else q for q in pts]; track(n, lay, pts, w, fit(pts, R))
def re(n, lay, box, pts, R=.3, w=.1): wipe(n, *box, (lay,), False); T(n, lay, pts, w, R)
def bulge(net, y, d, x1, x2):
    """a straight In6 line steps aside by d between x1 and x2"""
    h = [t for t in b.GetTracks() if t.Type() != VT and short(t.GetNetname()) == net and L(t.GetLayer()) == 'In6.Cu' and near((0, P(t.GetStart())[1]), (0, y)) and near((0, P(t.GetEnd())[1]), (0, y)) and min(P(t.GetStart())[0], P(t.GetEnd())[0]) < x1 and max(P(t.GetStart())[0], P(t.GetEnd())[0]) > x2]
    assert len(h) == 1, (net, len(h)); a, c = sorted((P(h[0].GetStart()), P(h[0].GetEnd()))); w = mm(h[0].GetWidth()); off(h[0]); e = abs(d); T(net, 'In6.Cu', [a, (x1, y), (x1 + e, y + d), (x2 - e, y + d), (x2, y), c], w, .2)
W = .3
if 1:                                                                                                     # U401
    k, d = 'Net-(D410-K2)', 'Net-(C468-Pad1)'; XV = 59.763
    wipe(k, 57.6, 32.5, 66.3, 43.6, ALL); novia(k, (55.35, 38.638)); wipe(k, 55.3, 38.2, 58.3, 38.8, ('In6.Cu',), False); wipe(d, 66, 32.5, 69.8, 42.4, ALL)
    wipe(G, 57.3, 33, 69, 42.2, ('B.Cu',), False); wipe(G, 56.6, 40.3, 58.4, 40.4, ('B.Cu',), False); wipe(G, 63.7, 28.5, 67.7, 34.7, ('B.Cu',)); wipe(G, 59.7, 36, 61.5, 36.8, ('In1.Cu',), False)
    for c, y in (('C467', 33.95), ('C464', 34.75), ('C491', 37.25), ('C461', 40.25), ('C463', 41.05)): put(c, '1', (XV, y), 'R')
    put('C493', '1', (59.75, 38.15), 'R')
    for c, x, y, t in (('C466', 63.45, 33.062, 'D'), ('C465', 65.95, 33.062, 'D'), ('C470', 66.95, 33.062, 'D'), ('C462', 65.95, 41.94, 'U'), ('C469', 66.95, 41.94, 'U')): put(c, '1', (x, y), t); fvia(d if c in ('C469', 'C470') else k, (x, y), .4)
    for c in ('C464', 'C461'): fvia(k, at(c + '.1'), .4)
    # supply, top side: bars
    T(k, 'F.Cu', ['U401.48', (60.45, 34.75), 'U401.51'], R=.2); T(k, 'F.Cu', [(60.45, 33.75), (63.45, 33.75), 'U401.42']); T(k, 'F.Cu', ['U401.45', (61.95, 33.75)])
    T(k, 'F.Cu', ['U401.1', (60.45, 38.75), 'U401.59'], R=.2); T(k, 'F.Cu', ['U401.62', (60.45, 40.25)])
    T(k, 'F.Cu', ['U401.4', (61.95, 41.25), (65.95, 41.25), 'U401.12'], R=.2); [T(k, 'F.Cu', [f'U401.{p}', (at(f'U401.{p}')[0], 41.25)]) for p in (7, 8, 11)]
    # supply, back side: straight through the capacitors
    T(k, 'B.Cu', ['C464.1', 'C467.1'], W); T(k, 'B.Cu', ['C461.1', 'C463.1'], W); put('C460', '1', (58.2, 41.05), 'U'); T(k, 'B.Cu', ['C460.1', 'C463.1'], W)
    micro(k, (55.35, 40.55)); T(k, 'In6.Cu', [(55.35, 40.55), (XV, 40.55), 'C461.1'], R=.1)
    put('C468', '1', (68.4, 35.25), 'D'); fvia(d, (67.65, 35.25), .4); T(d, 'B.Cu', [(67.65, 35.25), 'C468.1'], W)
    # ground
    for c in ('C464', 'C491', 'C493', 'C461'): T(G, 'B.Cu', [c + '.2', (61.4, at(c + '.2')[1])], W)
    T(G, 'B.Cu', ['C467.2', 'C464.2'], W); T(G, 'B.Cu', ['C463.2', 'C461.2'], W)
    for c, y in (('C466', 34.7), ('C465', 34.7), ('C470', 34.7), ('C462', 40.3), ('C469', 40.3)): T(G, 'B.Cu', [c + '.2', (at(c + '.2')[0], y)], W)
    T(G, 'B.Cu', ['C468.2', (67.0, at('C468.2')[1])], .8); T(G, 'B.Cu', ['C460.2', (56.65, at('C460.2')[1])], W)
    n = 'Net-(U401-SYNC)'; put('R490', '1', (58.5, 36.1), 'L'); novia(n, (58.5, 36.2)); micro(n, (58.5, 36.1)); re(n, 'In6.Cu', (58.4, 33.65, 58.6, 36.3), [(58.5, 33.707), (58.5, 36.1)])
    n = 'Net-(U401-VREF)'; wipe(n, 58, 37, 60, 37.5, ('B.Cu',), False); put('C490', '2', (at('R490.2')[0], 37.25), 'R'); T(n, 'B.Cu', ['C490.1', 'C491.1'], W)
    T(G, 'B.Cu', ['R490.2', 'C490.2'], W); T(G, 'B.Cu', [(at('R490.2')[0], 36.615), (61.4, 36.615)], .2)
    T(G, 'In1.Cu', ['U401.55', (61.45, 36.75), (61.45, 37.5)])
    T(G, 'B.Cu', ['R488.2', 'R482.2'], W); T(G, 'B.Cu', ['R486.2', (at('R486.2')[0], 28.684)], W); fvia(G, (at('R486.2')[0], 28.684))
    # signals that make room
    n = 'PA_CONVST'; re(n, 'In1.Cu', (64.95, 39.1, 70.4, 42.4), [(65.05, 39.157), (65.05, 41.25), (67.4, 41.25), (67.4, 42.05), (70.35, 42.05)], w=.12)
    n = 'SA_CSB_N'; novia(n, (61.643, 40.957), (65.9, 40.85)); micro(n, (61.643, 40.83), True); micro(n, (66.1, 40.83), True); re(n, 'F.Cu', (61.5, 40.7, 66.2, 41), [(61.643, 40.83), (66.1, 40.83)])
    re(n, 'In1.Cu', (59.5, 40.9, 61.7, 41.4), [(59.557, 41.35), (61.643, 41.35), (61.643, 40.83)], R=.2); re(n, 'In1.Cu', (65.8, 34.7, 66.2, 40.9), [(66.1, 34.773), (66.1, 40.83)])
    n = 'SA_PDWN'; re(n, 'In1.Cu', (59.7, 39.7, 62.1, 43.1), [(62.021, 39.788), (62.021, 41.75), (61.05, 41.75), (59.746, 43.054)])
    n = X(417); re(n, 'In1.Cu', (59.7, 33.0, 60.35, 35.3), [(59.763, 35.25), (60.3, 35.25), (60.3, 33.057)])
    n = X(424); novia(n, (64.75, 43.3), (65.55, 44.1)); wipe(n, 62.9, 41.8, 64.9, 43.4, ('B.Cu',), False); wipe(n, 64.6, 43.2, 65.7, 44.2, ('In6.Cu',), False); wipe(n, 65.5, 44, 67.2, 44.2, ('B.Cu',), False)
    T(n, 'B.Cu', ['C432.1', (63.42, 41.95), (64.68, 43.21), (64.68, 43.32)]); micro(n, (64.68, 43.32)); T(n, 'In6.Cu', [(64.68, 43.32), (64.68, 44.09)]); micro(n, (64.68, 44.09)); T(n, 'B.Cu', [(64.68, 44.09), (67.1, 44.09)])
    n = 'Net-(U401-CLK-)'; novia(n, (65.75, 43.3)); wipe(n, 64.3, 41.9, 65.9, 43.4, ('B.Cu',), False); wipe(n, 65.7, 43.2, 68.3, 46.4, ('In6.Cu',), False)
    T(n, 'B.Cu', ['R480.2', (64.38, 42.18), (65.13, 42.93), (65.13, 43.32)]); micro(n, (65.13, 43.32)); T(n, 'In6.Cu', [(65.13, 43.32), (67.25, 45.44), (67.25, 45.875)])
    for c, y, e, x in ((10, 42.9, .2, 65.254), (2, 42.52, .2, 65.419), (9, 42.14, .2, 65.584), (1, 41.76, -.22, 65.56), (8, 41.38, -.22, 65.395), (0, 41.0, -.22, 65.23)): bulge(f'DAC_CLK{c}', y, e, x, 132.9 - x)
if 1:                                                                                                     # U501
    k, d = 'Net-(D510-K2)', 'Net-(C568-Pad1)'; XV = 113.888; Y = 41.91
    wipe(k, 106, 32, 114.75, 43.5, ('F.Cu', 'B.Cu', 'In1.Cu', 'In6.Cu')); wipe(k, 104.9, 34.5, 107.4, 42, ALL); wipe(k, 111.5, 34.6, 113.95, 40.26, ('In4.Cu',), False); wipe(k, 114, 40, 115.6, 42, ('B.Cu',), False); wipe(d, 104.4, 32.5, 108.5, 42.6, ALL)
    wipe(k, 114.3, 33.9, 115.5, 34.3); wipe(k, 115.3, 32.9, 116.6, 34.2, ('In6.Cu',), False)
    wipe(G, 106, 33, 113.35, 42.5, ('B.Cu',), False); wipe(G, 112.4, 34, 115.4, 35.9, ('B.Cu',), False); wipe(G, 112, 36, 115.95, 39.3, ('B.Cu',), False); wipe(G, 112.2, 35.6, 117, 36.3, ('B.Cu',), False); wipe(G, 104.8, 36.7, 106.6, 36.9, ('B.Cu',), False); wipe(G, 112.9, 32.9, 114.6, 34.6, ('B.Cu',), False)
    novia(G, (104.225, 40.25), (103.125, 39.15), (103.075, 39.45)); wipe(G, 102.2, 39.1, 104.3, 40.3, ('In6.Cu',), False); wipe(G, 104.2, 40.2, 107.8, 41.5, ('B.Cu',), False); wipe(G, 103.0, 38.5, 104.5, 39.5, ('B.Cu',), False); T(G, 'B.Cu', ['C240.1', (103.65, 39.375), (104.425, 38.6)])
    for c, y in (('C563', 33.95), ('C561', 34.75), ('C591', 37.75), ('C564', 40.25), ('C567', 41.05)): put(c, '1', (XV, y), 'L')
    put('C593', '1', (113.9, 36.85), 'L')
    for c, x, y, t in (('C566', 110.2, Y, 'U'), ('C565', 107.7, Y, 'U'), ('C570', 106.7, Y, 'U'), ('C562', 107.7, 33.062, 'D'), ('C569', 106.7, 33.062, 'D')): put(c, '1', (x, y), t); fvia(d if c in ('C569', 'C570') else k, (x, y), .4)
    for c in ('C561', 'C564'): fvia(k, at(c + '.1'), .4)
    T(k, 'F.Cu', ['U501.48', (113.2, 40.25), 'U501.51'], R=.2); T(k, 'F.Cu', ['U501.45', (111.7, 41.25), (113.2, 41.25)])
    T(k, 'F.Cu', ['U501.1', (113.2, 32.35), (110.2, 32.35), 'U501.7']); T(k, 'F.Cu', ['U501.4', (111.7, 32.35)]); T(k, 'F.Cu', ['U501.7', (110.2, 33.75), (107.7, 33.75), 'U501.12'], R=.2); [T(k, 'F.Cu', [f'U501.{p}', (at(f'U501.{p}')[0], 33.75)]) for p in (8, 11)]
    micro(k, (XV, 36.25), True); T(k, 'In1.Cu', ['C561.1', (XV, 36.25)]); T(k, 'B.Cu', ['C561.1', 'C563.1'], W); T(k, 'B.Cu', ['C564.1', 'C567.1'], W); T(k, 'B.Cu', ['C564.1', (115.45, 40.25), 'C560.1'])
    q = (115.45, 33.95); T(k, 'B.Cu', ['C563.1', q]); micro(k, q); T(k, 'In6.Cu', [q, (116.55, 33.95), (116.55, 32.988)])
    for c in ('C561', 'C591', 'C593', 'C564'): T(G, 'B.Cu', [c + '.2', (112.25, at(c + '.2')[1])], .1 if c == 'C593' else W)
    T(G, 'B.Cu', ['C563.2', 'C561.2'], W); T(G, 'B.Cu', ['C567.2', 'C564.2'], W)
    for c, y in (('C566', 40.3), ('C565', 40.3), ('C570', 40.3), ('C562', 34.7), ('C569', 34.7)): T(G, 'B.Cu', [c + '.2', (at(c + '.2')[0], y)], W)
    n = 'Net-(U501-VREF)'; wipe(n, 113.8, 37.6, 115, 37.9, ('B.Cu',), False); T(n, 'B.Cu', ['C590.1', 'C591.1'], W)
    T(G, 'B.Cu', ['C590.2', (at('C590.2')[0], 38.55), (112.25, 38.55)], W); T(G, 'B.Cu', ['C560.2', (115.45, 38.55)], W); T(G, 'B.Cu', ['R590.2', (at('R590.2')[0], 35.7), (112.25, 35.7)])
    T(G, 'B.Cu', ['C568.2', (106.6, at('C568.2')[1])], .8); fvia(d, (106.0, at('C568.1')[1]), .4); T(d, 'B.Cu', [(106.0, at('C568.1')[1]), 'C568.1'], W)
    wipe(G, 107, 43.6, 110.4, 44.8, ('B.Cu',), False); T(G, 'B.Cu', ['R582.2', (110.325, at('R582.2')[1]), (110.325, 44.7)], .2)
    wipe(G, 112.3, 36.8, 117.3, 38.4, ('F.Cu',), False); wipe(G, 116.1, 36.4, 117.2, 38, ('F.Cu',), False); T(G, 'F.Cu', ['U501.55', (112.25, 38.25)], .2); T(G, 'F.Cu', ['R592.2', (at('R592.2')[0], 37.95), 'U302.43'], .2)
    # ground of the oscillator Y201: the way round along the edge of U501 is not needed
    shift('Y201', 0, .075); fvia(G, at('Y201.2'), .4); wipe(G, 101.4, 40.2, 102.3, 40.45, ('In6.Cu',), False); T(G, 'In6.Cu', [(101.425, 40.4), (102.25, 40.4)]); wipe(G, 101.2, 40.3, 102.3, 41.3, ('F.Cu',), False); wipe(G, 98.2, 40.8, 101.3, 41.3, ('F.Cu',), False); T(G, 'F.Cu', [(98.25, 40.85), (98.7, 41.3), (102.25, 41.3), 'Y201.2'])
    n = 'PB_SDI'; re(n, 'F.Cu', (97.1, 37.8, 101.3, 40.5), [(100.65, 37.9), (101.1, 37.9), (101.1, 39.66), (99.44, 39.66), (99.1, 40.0), (99.1, 40.2), (98.9, 40.4), (97.149, 40.4)])
    novia(G, (105.25, 33.25), (105.75, 34.05), (105.75, 35.45)); wipe(G, 102.24, 33.2, 105.8, 40.41, ('F.Cu',), False); wipe(G, 105.2, 33.2, 106.75, 35.5, ('In1.Cu',), False)
    n = 'PB_SCLK'; re(n, 'F.Cu', (111.6, 30.5, 116.3, 32.5), [(111.65, 30.6), (112.2, 30.6), (114.05, 32.45), (116.25, 32.45)])
    n = 'SB_SYNC'; novia(n, (114.4, 40.6)); micro(n, (114.4, 40.625)); T(n, 'B.Cu', [(114.4, 40.6), (114.4, 40.625)])
    n = X(517); re(n, 'In1.Cu', (107.4, 39.7, 113.9, 43), [(113.888, 39.75), (113.45, 39.75), (111.7, 41.5), (108.95, 41.5), (107.5, 42.95)])
    n = 'I2C_SDA'; re(n, 'In4.Cu', (106.8, 40.9, 111.9, 43.65), [(106.857, 40.95), (109.85, 40.95), (111.85, 42.95), (111.85, 43.6)])
    D = 2.5                                                                                               # the clocks step aside for pin 42 (110.2) as well, in one piece
    for c in (15, 7, 14, 6, 13):
        for t in list(b.GetTracks()):
            if t.Type() == VT or short(t.GetNetname()) != f'DAC_CLK{c}' or L(t.GetLayer()) != 'In6.Cu': continue
            p, q = P(t.GetStart()), P(t.GetEnd()); i = lambda z: 108.9 < z[0] < 109.95
            if i(p) and i(q): t.Move(V((D, 0)))
            elif i(p): t.SetStart(V((p[0] + D, p[1])))
            elif i(q): t.SetEnd(V((q[0] + D, q[1])))
for r in ('U401', 'U501'): nodrops(*[f(z) for z in ((at(r + '.65')[0] - 5.5, at(r + '.65')[1] - 9), (at(r + '.65')[0] + 5.5, at(r + '.65')[1] + 9)) for f in (lambda z: z[0], lambda z: z[1])])
done(sys.argv[2])
