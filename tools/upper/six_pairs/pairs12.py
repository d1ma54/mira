#!/usr/bin/env python3
"""pairs12.py : geometry of the twelve slot pairs of the AFE card (In4) as data.
Every half is a chain of lines: V(x) vertical, Hz(y) horizontal, D(c) x-y=c (down-right), A(s) x+y=s (down-left).
Corners are the intersections of neighbouring lines, so a pair is one centre line with a half pitch; the pitch may change
from line to line (0.21 mm under the FPGA, 0.30 mm = 100 ohm on In4 outside) without a jog.
'Left' is the half that arrives on the left at the slot; it is always the P contact."""
import math
Q2 = math.sqrt(2)
V = lambda x: ('V', x); Hz = lambda y: ('H', y); D = lambda c: ('D', c); A = lambda s: ('A', s)
COEF = {'V': (1, 0), 'H': (0, 1), 'D': (1, -1), 'A': (1, 1)}
def cross(l, m):
    (a, b), p = COEF[l[0]], l[1]; (c, d), q = COEF[m[0]], m[1]; det = a * d - b * c
    if abs(det) < 1e-9: raise ValueError('parallel %s %s' % (l, m))
    return ((p * d - b * q) / det, (a * q - p * c) / det)
def off(l, h, left):
    """line shifted by h to the left half (smaller x going down; lower y going right)"""
    s = -1 if left else 1
    if l[0] == 'S': return A(l[1] - l[3] + l[2]) if left else D(l[1] + l[3] - l[2])      # spread of a vertical pair at height l[2], from half pitch l[3]
    return (l[0], l[1] + {'V': s * h, 'D': s * h * Q2, 'A': s * h * Q2, 'H': -s * h}[l[0]])
def chain(S, lines, E):
    lines = [l for i, l in enumerate(lines) if not i or l[0] != lines[i - 1][0] or abs(l[1] - lines[i - 1][1]) > 1e-6]
    pts = [S] + [cross(a, b) for a, b in zip(lines, lines[1:])] + [E]
    out = [pts[0]]
    for p in pts[1:]:
        if math.dist(p, out[-1]) > 1e-4: out.append((round(p[0], 4), round(p[1], 4)))
    return out
I, O = .105, .15                                                   # half pitch: under the FPGA / outside
YU, YD = 84.85, 85.35                                              # the two rows of slot vias
def k(i): return 97.475 + .51 * i                                  # x of slot via i
def jog(x0, x1, y):                                                # lane x0 -> x1, leaving the lane at y
    return [] if abs(x1 - x0) < 1e-6 else [D(x0 - y)] if x1 > x0 else [A(x0 + y)]
def tail(xl, h, kl, kr, yl, yr, dl, dr):
    """from the lane centre xl to vias kl (left) and kr (right); yl, yr: where each half leaves the lane"""
    a, b = xl - h, xl + h
    return jog(a, kl, yl) + [V(kl)], (kl, dl), jog(b, kr, yr) + [V(kr)], (kr, dr)
PAIR = {}
def pair(name, SL, SR, HL, HR, C, T, up=None):
    """SL, SR start points; HL, HR lead lines of the halves; C [(line, half pitch)]; T = tail(...)"""
    tl, el, tr, er = T
    PAIR[name] = (chain(SL, HL + [off(l, h, True) for l, h in C] + tl, el), chain(SR, HR + [off(l, h, False) for l, h in C] + tr, er))
# ---- left half of the FPGA: exits down through the free In4 under bank 3
W = [88.145, 88.735, 89.325, 89.915, 90.505, 91.095, 91.775]        # window south of the FPGA, right of SRR_SCK
c3 = 44.31; dc = .587                                              # .415 mm between pair centres under the FPGA
pair('TX0', (82.025, 33.0), (82.825, 33.0), [V(82.025), A(115.825 - .21 * Q2)], [A(115.825)],
     [(V(81.825), I), (D(c3 - 3 * dc), I), (V(W[0]), O), (D(29.36), O), (V(97.015), O), (D(25.36), O), (V(97.485), O)],
     tail(97.485, O, k(0), k(1), 84.0, 83.75, YD, YU))
pair('TX1', (83.625, 32.2), (83.625, 33.0), [A(115.825), V(83.225)], [V(83.625)],
     [(A(116.68 - .105 * Q2), I), (V(82.325), I), (D(c3 - 2 * dc), I), (V(W[1]), O), (D(30.2), O), (V(97.605), O), (D(26.195), O), (V(98.075), O)],
     tail(98.075, O, k(2), k(3), 83.5, 83.25, YD, YU))
pair('TX2', (82.825, 35.4), (83.625, 35.4), [V(82.825), D(82.825 - 35.75)], [V(83.625), A(83.625 + 35.75)],
     [(V(83.225), I), (D(c3 - dc), I), (V(W[2]), O), (D(40.05), O), (V(94.53), O), (D(34.36), O), (V(98.195), O), (D(27.03), O), (V(99.878), O)],
     tail(99.878, O, k(5), k(6), 83.1, 82.85, YU, YD))
pair('TX3', (84.425, 33.8), (84.425, 34.6), [A(84.425 + 33.8), V(84.03), D(84.03 - 34.95)], [V(84.425)],
     [(V(84.32), I), (D(c3), I), (V(W[3]), O), (D(40.885), O), (V(95.12), O), (D(35.2), O), (V(98.785), O), (D(27.866), O), (V(101.325), O)],
     tail(101.325, O, k(7), k(8), 83.1, 83.1, YU, YD))
# ---- inputs, bank 7, south-east corner
pair('RX0', (90.055, 39.41), (90.86, 39.4), [V(90.055), D(90.055 - 39.45)], [V(90.86), A(90.86 + 39.45)],
     [(V(W[4]), I), (('S', W[4], 44.6, I), O), (V(W[4]), O), (D(41.72), O), (V(99.375), O), (D(28.701), O), (V(102.855), O)],
     tail(102.855, O, k(10), k(11), 83.1, 83.1, YD, YU))
pair('RX1', (91.625, 39.4), (91.625, 40.2), [A(91.625 + 39.4)], [A(91.625 + 40.2)],
     [(V(W[5]), I), (('S', W[5], 44.6, I), O), (V(W[5]), O), (D(42.555), O), (V(99.965), O), (D(29.536), O), (V(103.58), O), (D(103.58 - 76.25), O), (V(104.25), O)],
     tail(104.25, O, k(12), k(13), 82.95, 83.2, YD, YU))
pair('TRIG', (91.625, 42.6), (91.625, 41.8), [V(91.625)], [D(91.625 - 41.8), V(92.02), A(92.02 + 43.2)],
     [(V(W[6]), O), (D(43.3895), O), (V(100.555), O), (D(30.371), O), (V(105.77), O)],
     tail(105.77, O, k(15), k(16), 82.95, 83.2, YU, YD))
# ---- right half: TX4 on In1 to the edge as before, the others leave to the right on In4
pair('TX4', (94.8, 37.6), (94.85, 37.05), [Hz(37.6)], [Hz(37.05)],
     [(D(57.65), O), (V(97.5), O), (D(55.95), O), (V(101.145), O), (D(31.206), O), (V(107.16), O), (D(107.16 - 79.9), O), (V(107.57), O)],
     tail(107.57, O, k(17), k(18), 83.21, 83.26, YU, YD))
pair('TX5', (90.025, 35.4), (90.825, 35.4), [V(90.025), D(90.025 - 35.7)], [V(90.825), D(90.825 - 35.65)],
     [(Hz(35.985), I), (D(58.572), O), (V(98.09), O), (D(56.7844), O), (V(102.49), O), (D(102.49 - 58.4), O), (V(102.82), O), (D(32.2), O), (V(107.75), O), (D(28.1), O), (V(108.16), O)],
     tail(108.16, O, k(20), k(21), 83.4, 83.4, YD, YU))
pair('TX6', (89.225, 34.6), (89.225, 33.8), [A(89.225 + 34.6)], [D(89.225 - 33.8)],
     [(Hz(34.2), O), (D(59.4064), O), (V(98.68), O), (D(57.6188), O), (V(103.09), O), (D(45.2), O), (V(104.4), O), (D(33.035), O), (V(108.34), O), (D(28.94), O), (V(108.75), O)],
     tail(108.75, O, k(22), k(23), 83.4, 83.4, YD, YU))
R0 = 115.45
pair('TX7', (90.825, 33.0), (91.625, 33.0), [V(90.825), D(90.825 - 33.3)], [D(91.625 - 33.0)],
     [(Hz(33.505), I), (D(60.2408), O), (V(99.27), O), (D(58.4532), O), (V(108.9), O), (D(51.15), O), (V(110.495), O), (D(35.1), O), (V(115.875), O)],
     tail(115.875, O, R0, R0 + .51, 83.3, 83.6, YD, YU))
pair('LINK_CLK', (88.83, 28.5), (89.62, 28.5), [V(88.83), D(59.80)], [V(89.62), D(60.225)],
     [(Hz(32.445), I), (D(62.87), O), (V(109.5), O), (D(51.985), O), (V(111.085), O), (D(35.95), O), (Hz(79.42), O), (D(117.32 - 79.9), O), (V(117.32), O)],
     tail(117.32, O, R0 + 4.25 * .51 - .0175, R0 + 5.25 * .51 - .0175, 82.95, 82.7, YD, YU))
# contact of the left half (P), the right half has the next one
CONTACT = dict(TX0=82, TX1=227, TX2=85, TX3=230, RX0=88, RX1=233, TRIG=91, TX4=236, TX5=94, TX6=239, TX7=247, LINK_CLK=250)
BALL = dict(TX0=('R14', 'P13'), TX1=('T13', 'R12'), TX2=('P14', 'N13'), TX3=('N11', 'M11'), RX0=('F5', 'F4'), RX1=('F3', 'E3'), TRIG=('C3', 'D3'),
            TX4=('K5', 'K4'), TX5=('N4', 'P3'), TX6=('M6', 'N6'), TX7=('P4', 'R3'), LINK_CLK=('P6', 'P5'))
XY = lambda b: (80.825 + .8 * (16 - int(b[1:])), 31.8 + .8 * 'TRPNMLKJHGFEDCBA'.index(b[0]))
# copper from the balls to the vias on F.Cu: straight 45 degree stubs, TX2 and TX5 with a leg between two ball columns
FST = {}
for _n, _e in dict(TX0=((82.025, 33.0), (82.825, 33.0)), TX1=((83.625, 32.2), (83.625, 33.0)), TX2=((82.825, 33.8), (83.625, 34.6)), TX3=((84.425, 33.8), (84.425, 34.6)),
                   RX0=((90.055, 39.41), (90.86, 39.4)), RX1=((91.625, 39.4), (91.625, 40.2)), TRIG=((91.625, 42.6), (91.625, 41.8)),
                   TX5=((90.025, 34.6), (90.825, 33.8)), TX6=((89.225, 34.6), (89.225, 33.8)), TX7=((90.825, 33.0), (91.625, 33.0))).items():
    for _i in (0, 1):
        _p = [XY(BALL[_n][_i]), _e[_i]]
        if _n in ('TX2', 'TX5'): _p.append(PAIR[_n][_i][0])
        FST[(_n, 'LR'[_i])] = _p
def length(p): return sum(math.dist(a, b) for a, b in zip(p, p[1:]))
def sdist(p, q, r, s):
    """distance of two segments"""
    def pt(a, b, c):
        d = (c[0] - b[0], c[1] - b[1]); n = d[0] ** 2 + d[1] ** 2; t = max(0, min(1, ((a[0] - b[0]) * d[0] + (a[1] - b[1]) * d[1]) / n)) if n else 0
        return math.hypot(a[0] - b[0] - t * d[0], a[1] - b[1] - t * d[1])
    def o(a, b, c): return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    if o(p, q, r) * o(p, q, s) < 0 and o(r, s, p) * o(r, s, q) < 0: return 0.0
    return min(pt(p, r, s), pt(q, r, s), pt(r, p, q), pt(s, p, q))
if __name__ == '__main__':
    import itertools
    H = {(n, s): PAIR[n][i] for n in PAIR for i, s in enumerate('LR')}
    for n in PAIR:
        l, r = PAIR[n]; print('%-8s L %.2f R %.2f diff %+.2f' % (n, length(l), length(r), length(l) - length(r)))
        for p in (l, r):
            for a, b in zip(p, p[1:]):
                dx, dy = abs(a[0] - b[0]), abs(a[1] - b[1])
                if min(dx, dy) > 2e-3 and abs(dx - dy) > 2e-3: print('   not 45 deg', a, b)
            for a, b, c in zip(p, p[1:], p[2:]):
                u, v = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1]); co = (u[0] * v[0] + u[1] * v[1]) / math.hypot(*u) / math.hypot(*v)
                if co < .7: print('   sharp bend at', b, 'cos %.2f' % co)
    for (a, pa), (b, pb) in itertools.combinations(H.items(), 2):
        m = min((sdist(p, q, r, s), p, q, r, s) for p, q in zip(pa, pa[1:]) for r, s in zip(pb, pb[1:])); lim = .21 if a[0] == b[0] else .29
        if m[0] < lim - 2e-4: print('close', a, b, '%.3f' % m[0], m[1:])
