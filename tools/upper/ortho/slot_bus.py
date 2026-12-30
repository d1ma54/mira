#!/usr/bin/env python3
"""slot_bus.py : the slot bus on In4 at right angles (30.12.2026, asked by the project manager): geometry as data, checked against the board.
slot_bus.py IN [OUT]. Without OUT only the check. Replaces the lines of six_pairs/pairs12.py; helpers are taken from there.
Picture: down from the FPGA, one band to the right between the DAC bus rows (y 50..57), down between the via columns of the channels, a second band (y 71.6..76.9), down to the contacts.
45 degrees only where a pair opens to its two vias and at three places where the vias of a channel stand closer than a straight pair needs."""
import sys, os, math, collections; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'six_pairs')); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'finish'))
import pairs12 as PP; from pairs12 import V, Hz, D, A, k, I, O, YU, YD, chain, jog
W = lambda y: ('W', y); PP.COEF['W'] = (0, 1); _off = PP.off
PP.off = lambda l, h, left: ('W', l[1] + (-h if left else h)) if l[0] == 'W' else _off(l, h, left)
NEW = {}
def pair(name, SL, SR, HL, HR, C, T): PP.PAIR.pop(name, None); PP.pair(name, SL, SR, HL, HR, C, T); NEW[name] = PP.PAIR[name]
tail = PP.tail
L = dict(TX0=88.23, TX1=88.82, TX2=89.41, TX3=90.0, RX0=90.59, RX1=91.18, TRIG=91.775, TX4=96.6, TX5=97.2, TX6=99.9, TX7=100.49, LINK=101.08)     # first way down
B1 = dict(TX2=57.1, TX3=56.5, RX0=55.9, RX1=55.3, TRIG=54.7, TX4=54.1, TX5=53.5, TX6=52.9, TX7=50.6, LINK=50.0)                                   # first band
M = dict(TX0=88.23, TX1=88.82, TX2=99.645, TX3=100.235, RX0=100.825, RX1=101.415, TRIG=102.82, TX4=104.235, TX5=104.825, TX6=105.415, TX7=116.07, LINK=117.3)
B2 = dict(TX6=71.6, TX5=72.2, TX4=72.8, TRIG=73.4, RX1=74.0, RX0=74.6, TX3=75.2, TX2=75.8, TX1=76.4, TX0=77.0)
E = dict(TX0=97.4, TX1=98.07, TX2=100.03, TX3=101.3, RX0=102.83, RX1=104.3, TRIG=105.625, TX4=107.25, TX5=107.84, TX6=108.43)
def way(n, *more): return [(V(L[n]), O), (Hz(B1[n]), O), (V(M[n]), O)] + ([(Hz(B2[n]), O), (V(E[n]), O)] if n in B2 else []) + list(more)
R0 = 115.45
pair('TX0', (82.025, 33.0), (82.825, 33.0), [V(82.025)], [V(82.825)], [(W(33.72), I), (V(81.825), I), (Hz(43.945), I), (V(L['TX0']), O), (Hz(B2['TX0']), O), (V(E['TX0']), O)], tail(E['TX0'], O, k(0), k(1), 83.9, 83.9, YD, YU))
pair('TX1', (83.625, 32.2), (83.625, 33.0), [W(32.2), V(83.22)], [V(83.625)], [(W(34.2), I), (V(82.325), I), (Hz(43.53), I), (V(L['TX1']), O), (Hz(B2['TX1']), O), (V(E['TX1']), O)], tail(E['TX1'], O, k(2), k(3), 83.5, 83.3, YD, YU))
pair('TX2', (82.825, 35.4), (83.625, 35.4), [V(82.825), D(82.825 - 35.75)], [V(83.625), A(83.625 + 35.75)], [(V(83.225), I), (Hz(43.115), I), (V(L['TX2']), O), (Hz(B1['TX2']), O), (V(M['TX2']), O), (D(M['TX2'] - B2['TX2']), O), (V(E['TX2']), O), (A(99.875 + 80.05), O), (V(99.73), O)], tail(99.73, O, k(5), k(6), 82.7, 82.45, YU, YD))
pair('TX3', (84.425, 33.8), (84.425, 34.6), [W(33.8), V(84.0), D(84.0 - 34.9)], [V(84.425)], [(V(84.32), I), (Hz(42.7), I)] + way('TX3'), tail(E['TX3'], O, k(7), k(8), 83.6, 83.6, YU, YD))
pair('RX0', (90.055, 39.41), (90.86, 39.4), [V(90.055), D(90.055 - 39.65)], [V(90.86), A(90.86 + 39.65)], [(V(L['RX0']), I), (('S', L['RX0'], 44.6, I), O)] + way('RX0'), tail(E['RX0'], O, k(10), k(11), 83.6, 83.6, YD, YU))
pair('RX1', (91.625, 39.4), (91.625, 40.2), [V(91.625), W(39.8)], [W(40.2)], [(V(L['RX1'] - .055), I), (('S', L['RX1'], 44.6, I), O)] + way('RX1'), tail(E['RX1'], O, k(12), k(13), 82.75, 83.0, YD, YU))
pair('TRIG', (91.625, 42.6), (91.625, 41.8), [V(91.625)], [Hz(41.8), V(92.02), A(92.02 + 43.2)], way('TRIG', (D(105.772 - 80.05), O), (V(105.92), O)), tail(105.92, O, k(15), k(16), 82.6, 82.85, YU, YD))
pair('TX4', (94.8, 37.6), (94.85, 37.05), [Hz(37.6)], [Hz(37.05)], way('TX4', (D(107.25 - 80.24), O), (V(107.57), O)), tail(107.57, O, k(17), k(18), 83.21, 83.26, YU, YD))
pair('TX5', (90.025, 35.4), (90.825, 35.4), [V(90.025)], [V(90.825)], [(Hz(35.985), I)] + way('TX5', (D(107.84 - 79.995), O), (V(108.16), O)), tail(108.16, O, k(20), k(21), 83.4, 83.4, YD, YU))
pair('TX6', (89.225, 34.6), (89.225, 33.8), [A(89.225 + 34.6)], [D(89.225 - 33.8)], [(Hz(34.2), O)] + way('TX6', (D(108.43 - 79.75), O), (V(108.75), O)), tail(108.75, O, k(22), k(23), 83.4, 83.4, YD, YU))
pair('TX7', (90.825, 33.0), (91.625, 33.0), [V(90.825)], [V(91.625)], [(Hz(33.505), I)] + way('TX7', (A(115.9 + 80.05), O), (V(115.73), O)), tail(115.73, O, R0, R0 + .51, 83.6, 83.6, YD, YU))
pair('LINK_CLK', (88.83, 28.5), (89.62, 28.5), [V(88.83)], [V(89.62)], [(Hz(31.1), O)] + way('LINK'), tail(M['LINK'], O, R0 + 4.25 * .51 - .0175, R0 + 5.25 * .51 - .0175, 82.95, 82.7, YD, YU))
NEW['RX1'] = ([(91.03, y) if abs(x - 91.02) < 1e-3 else (x, y) for x, y in NEW['RX1'][0]], NEW['RX1'][1])      # no step of 5 um; N keeps 0.2 mm from the holes of the TRIG vias
RIP = {'SLOT_ID0', 'SLOT_ID1', 'SLOT_ID2', 'PB_SDOB', 'I_SLOW4', 'I_SLOW5', 'I_SLOW12', 'Net-(U503A-+)', 'Net-(U503B-+)', 'Net-(D510-K1{slash}A2)'}   # single lines in the way: ortho.cpp lays them again
SINGLE = {'RESET_N': (.1, [(84.15, 28.6), (84.15, 28.25), (85.05, 27.35), (102.2, 27.35), (102.2, 48.95), (122.7875, 48.95), (122.7875, 80.5), (124.65, 80.5), (124.65, 85.0)]),
          'I2C_SCL': (.1, [(87.225, 32.6), (87.225, 27.65), (101.9, 27.65), (101.9, 49.25), (120.8, 49.25), (120.8, 82.5), (121.25, 82.95), (121.25, 85.2)]),
          'I2C_SDA': (.1, [(88.025, 32.6), (87.525, 32.1), (87.525, 27.95), (101.6, 27.95), (101.6, 49.55), (120.4, 49.55), (120.4, 85.2)])}
def lines():
    r = []
    for n, (l, q) in NEW.items():
        for h, p in (('P', l), ('N', q)):
            o = [p[0]]
            for c in p[1:]:
                while len(o) > 1 and abs((o[-1][0] - o[-2][0]) * (c[1] - o[-1][1]) - (o[-1][1] - o[-2][1]) * (c[0] - o[-1][0])) < 1e-6: o.pop()
                o.append(c)
            r.append((n + '_' + h, .09, o))
    return r + [(n, w, p) for n, (w, p) in SINGLE.items()]
def turn(a, m, c): return (m[0] - a[0]) * (c[1] - m[1]) - (m[1] - a[1]) * (c[0] - m[0])
def bend(a, m, c): u, v = (m[0] - a[0], m[1] - a[1]), (c[0] - m[0], c[1] - m[1]); return math.acos(max(-1, min(1, (u[0] * v[0] + u[1] * v[1]) / math.hypot(*u) / math.hypot(*v))))
def radii(l, r, R90=.6, R45=.5):
    """arcs with one centre where both halves turn together; shorter where the legs are short"""
    base = []
    for p in (l, r): base.append([0] + [R90 if bend(*p[i - 1:i + 2]) > 1.2 else R45 for i in range(1, len(p) - 1)] + [0])
    out = [list(base[0]), list(base[1])]; mate = {}
    for s, (own, oth) in enumerate(((l, r), (r, l))):
        for i in range(1, len(own) - 1):
            t = turn(*own[i - 1:i + 2]); c = [(math.dist(own[i], oth[j]), j) for j in range(1, len(oth) - 1) if turn(*oth[j - 1:j + 2]) * t > 0 and abs(bend(*oth[j - 1:j + 2]) - bend(*own[i - 1:i + 2])) < .1]
            if c and min(c)[0] < .62:
                j = min(c)[1]; a, m = own[i - 1], own[i]; q = oth[j]; side = ((m[0] - a[0]) * (q[1] - m[1]) - (m[1] - a[1]) * (q[0] - m[0])) / math.dist(a, m); mate[s, i] = (1 - s, j, abs(side), side * t > 0)       # last: the partner is inside
    for s in (0, 1):
        for i in range(1, len(out[s]) - 1):
            if (s, i) in mate and mate[s, i][3]: out[s][i] = base[s][i] + mate[s, i][2]
    for _ in range(40):                                                        # legs too short for two arcs: both arcs of the leg shrink, partners follow
        ok = True
        for s, p in enumerate((l, r)):
            for i in range(1, len(p)):
                tt = lambda j: out[s][j] * math.tan(bend(*p[j - 1:j + 2]) / 2) if 0 < j < len(p) - 1 else .03
                need = tt(i - 1) + tt(i); d = math.dist(p[i - 1], p[i])
                if need > d - .02:
                    ok = False; f = max(.02, d - .025) / need
                    for j in (i - 1, i):
                        if 0 < j < len(p) - 1:
                            out[s][j] *= f
                            if (s, j) in mate:
                                z, q, g, ins = mate[s, j]; out[z][q] = min(out[z][q], out[s][j] - g if ins and out[s][j] > g + .1 else out[s][j] + g if not ins else out[z][q])
        if ok: break
    return out
def rlen(p, r): return sum(math.dist(a, b) for a, b in zip(p, p[1:])) - sum(r[i] * (2 * math.tan(bend(*p[i - 1:i + 2]) / 2) - bend(*p[i - 1:i + 2])) for i in range(1, len(p) - 1))
if __name__ == '__main__':
    import lay, pcbnew; from lay import *; V_ = lay.V
    b = load(sys.argv[1]); LL = lines(); names = {n for n, _, _ in LL} | RIP; I4 = b.GetLayerID('In4.Cu'); u = fp('U201').GetCourtyard(pcbnew.F_CrtYd).BBox(); UB = [z / 1e6 for z in (u.GetLeft(), u.GetTop(), u.GetRight(), u.GetBottom())]; print('U201', UB)
    sd = PP.sdist; T = collections.defaultdict(list)
    ends = {n: (p[0], p[-1]) for n, _, p in LL}
    for t in b.GetTracks():
        if not t.IsOnLayer(I4): continue
        n = short(t.GetNetname())
        if n in names and t.Type() != VT: continue
        if t.Type() == VT and n in RIP and (t.GetPosition().y < 78e6): continue
        a, c = (lay.P(t.GetStart()), lay.P(t.GetEnd())); T[n].append((a, c, t.GetWidth(I4) / 2e6 if t.Type() == VT else t.GetWidth() / 2e6, t.Type() == VT))
    inU = lambda a, c, r: max(a[0], c[0]) + r > UB[0] and min(a[0], c[0]) - r < UB[2] and max(a[1], c[1]) + r > UB[1] and min(a[1], c[1]) - r < UB[3]
    hit = collections.defaultdict(set)
    for n, w, p in LL:
        for a, c in zip(p, p[1:]):
            for m, S in T.items():
                if m == n: continue
                for q, r, h, via in S:
                    if min(a[0], c[0]) - 1 > max(q[0], r[0]) or max(a[0], c[0]) + 1 < min(q[0], r[0]) or min(a[1], c[1]) - 1 > max(q[1], r[1]) or max(a[1], c[1]) + 1 < min(q[1], r[1]): continue
                    g = sd(a, c, q, r) - w / 2 - h; lim = .1 if inU(a, c, w / 2) and inU(q, r, h) else .2
                    if g < lim - 1e-3: hit[n, m, 'via' if via else 'track'].add((round(g, 3), tuple(round(z, 3) for z in q), tuple(round(z, 2) for z in a + c)))
    for z, s in sorted(hit.items()): print(*z, min(s))
    for i, (n, w, p) in enumerate(LL):
        for m, w2, q in LL[:i]:
            g, a, c, d, e = min((sd(a, c, d, e), a, c, d, e) for a, c in zip(p, p[1:]) for d, e in zip(q, q[1:])); own = n[:-1] == m[:-1] and n[-1] in 'PN'; lim = .1 if own or inU(a, c, 0) and inU(d, e, 0) else .2
            if g - (w + w2) / 2 < lim - 2e-3: print('close', n, m, '%.3f' % (g - (w + w2) / 2), a, c, d, e)
    D = {n: p for n, _, p in LL}; RR = {}
    for n in NEW:
        l, r = D[n + '_P'], D[n + '_N']; RR[n + '_P'], RR[n + '_N'] = radii(l, r); print('%-8s %.1f mm, P-N %+.2f' % (n, rlen(l, RR[n + '_P']), rlen(l, RR[n + '_P']) - rlen(r, RR[n + '_N'])), end='; ')
    print(); print('corners', sum(len(p) - 2 for _, _, p in LL), 'radii', sorted({round(x, 2) for q in RR.values() for x in q})[:12])
    if len(sys.argv) > 2 and not sys.argv[2].startswith('-'):
        for t in list(b.GetTracks()):
            if short(t.GetNetname()) in ends and t.Type() != VT and t.GetLayer() == I4: off(t)
        novia('GND', (102.25, 40.5)); fvia('GND', (102.66, 40.55), .4)                       # makes room for RESET_N, I2C_SCL, I2C_SDA side by side
        for t in list(b.GetTracks()):
            if t.GetNetname() == 'GND' and t.Type() != VT:
                for q, f in ((t.GetStart(), t.SetStart), (t.GetEnd(), t.SetEnd)):
                    if abs(q.x - 102250000) < 2000 and abs(abs(q.y / 1e6 - 40.6) - .1) < .002: f(V_((102.66, q.y / 1e6))); mark('GND', (102.66, 40.55))
        for n, w, p in LL: track(n, 'In4.Cu', p, w, (RR[n] if n in RR else [0] + [.5] * (len(p) - 2) + [0])[1:])
        done(sys.argv[2])
