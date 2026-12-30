#!/usr/bin/env python3
"""adc_pairs.py IN [OUT] : the LVDS pairs ADC - FPGA (In1, short parts on F.Cu) at right angles, without waves (30.12.2026, asked by the project manager).
Left half as data, right half is its mirror about x = 86.8275. Every pair: out of the ADC, one step up between the columns of its neighbours, on to the FPGA. 45 degrees only where a pair opens to its two vias."""
import sys, os, math, collections; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import slot_bus as SB; import lay, pcbnew; from lay import *; sd = SB.PP.sdist; PT = lay.P
h = .105; AX = 86.8275
def offs(c, s):
    """centre line shifted to the left hand (s = -1, half P) or the right hand (s = 1)"""
    o = []
    for i, p in enumerate(c):
        n = []
        for a, q in ((c[i - 1], p) if i else None, (p, c[i + 1]) if i + 1 < len(c) else None) if False else [z for z in ((c[i - 1], p) if i else None, (p, c[i + 1]) if i + 1 < len(c) else None) if z]:
            d = math.dist(a, q); n.append((-(q[1] - a[1]) / d, (q[0] - a[0]) / d))
        if len(n) == 1: v = n[0]
        else: k = 1 + n[0][0] * n[1][0] + n[0][1] * n[1][1]; v = ((n[0][0] + n[1][0]) / k, (n[0][1] + n[1][1]) / k)
        o.append((p[0] + s * h * v[0], p[1] + s * h * v[1]))
    return o
def fan(e, y, side, lead=.2):                    # from the point e level, then 45 degrees to the row y; side = 1 to the right
    d = abs(y - e[1]); return [e] + ([(e[0] + side * lead, e[1]), (e[0] + side * (lead + d), y)] if d > .006 else [])
G = {}                                            # net -> {layer: points}
X = dict(D1=71.35, D2=71.85, D3=72.35, FCO=72.85, DCO=73.35, D4=74.91, D5=75.41, D6=75.91, D7=76.41, CLK=76.91); PIN = dict(D1=34.0, D2=35.0, D3=36.0, FCO=37.0, DCO=38.0, D4=39.0, D5=40.0, D6=41.25)
ROW = dict(D3=35.855, FCO=36.95, DCO=38.05, D5=40.145)                # rows between the pins: room for one step of the shorter half (equal.py)
def adc(n, yp, xv, yr): yc = ROW.get(n, yp); return [fan((69.45, (41. if n == 'D6' else yp) + s * .25), yc + s * h, 1) for s in (-1, 1)], [offs([(70.2, yc), (xv, yc), (xv, yr), (79.0, yr)], s) for s in (-1, 1)]
def put_pair(n, P_, N_, lay_='In1.Cu'):
    for s, p in (('P', P_), ('N', N_)): G.setdefault('SA_' + (n[0] + s + n[1] if n[0] == 'D' and n[1].isdigit() else n + '_' + s), {}).setdefault(lay_, []).append(p)
YR = dict(D1=31.79, D2=33.0, D3=34.0, FCO=35.2, DCO=36.0, D4=33.655, D5=34.455, D6=35.4, D7=36.2, CLK=37.0)
VX = dict(D1=78.75, D2=78.75, D3=74.4, DCO=74.4, FCO=73.9)
for n in ('D1', 'D2', 'D3', 'FCO', 'DCO'):
    f, m = adc(n, PIN[n], X[n], YR[n]); put_pair(n, *[f[i] + m[i][1:3] + fan((VX[n], YR[n] + s * .2), YR[n] + s * h, -1, .15)[::-1] for i, s in enumerate((-1, 1))])
T = dict(D4=([(79.16, 33.55), (79.31, 33.4), (84.025, 33.4), (84.025, 34.2)], [(79.16, 33.76), (79.3, 33.9), (83.6, 33.9), (83.6, 35.0), (84.025, 35.0)]),
         D5=([(79.16, 34.35), (79.31, 34.2), (82.425, 34.2)], [(79.16, 34.56), (79.3, 34.7), (83.225, 34.7), (83.225, 35.0)]),
         D6=([(79.16, 35.295), (79.455, 35.0), (82.425, 35.0)], [(79.16, 35.505), (79.455, 35.8), (82.425, 35.8)]),
         D7=([(83.225, 36.095), (83.225, 35.8)], [(84.025, 36.305), (84.025, 35.8)]), CLK=([(83.225, 36.895), (83.225, 36.6)], [(84.025, 37.105), (84.025, 36.6)]))
for n in ('D4', 'D5', 'D6'):
    f, m = adc(n, PIN[n], X[n], YR[n]); t = [[(q[0], m[i][-1][1]) if k == 0 else q for k, q in enumerate(T[n][i])] for i in (0, 1)]
    put_pair(n, *[f[i] + m[i][1:3] + t[i] for i in (0, 1)])
def start(n, p, q, y): m = [offs([(68.2, y), (X[n], y), (X[n], YR[n]), (79.0, YR[n])], s) for s in (-1, 1)]; put_pair(n, *[e + m[i][1:3] + [(T[n][i][0][0], m[i][-1][1]), T[n][i][1]] for i, e in enumerate((p, q))])
start('CLK', [(65.99, 43.665), (66.19, 43.665), (66.275, 43.75)], [(64.38, 43.96)], 43.855)
start('D7', [(67.95, 42.6), (67.95, 42.765)], [(67.45, 42.6), (67.45, 42.975)], 42.87); ALT = {n: G.pop(n) for n in ('SA_DP7', 'SA_DN7')}     # the straight row stays on the right (D0 there)
# D7 of the left converter: the step of P comes down on the row above, which leaves room for the step of the clock under it
T7 = 41.25; m = [offs([(69.0, 42.305), (X['D7'], 42.305), (X['D7'], YR['D7']), (79.0, YR['D7'])], s) for s in (-1, 1)]
put_pair('D7', [(67.95, 42.6), (67.95, 42.765), (68.33, 42.765), (68.33, T7), (68.93, T7), (68.93, 42.2)] + m[0][1:3] + T['D7'][0], [(67.45, 42.6), (67.45, 42.975), (69.14, 42.975), (69.14, 42.41)] + m[1][1:3] + T['D7'][1])
m = [offs([(68.2, 31.61), (70.82, 31.61), (70.82, 30.871), (78.5, 30.871)], s) for s in (-1, 1)]
put_pair('D0', [(67.45, 32.3), (67.45, 31.505)] + m[0][1:3] + fan((78.75, 30.671), 30.766, -1, .15)[::-1], [(67.95, 32.3), (67.95, 31.715)] + m[1][1:3] + fan((78.75, 31.071), 30.976, -1, .15)[::-1])
# front: straight pairs from the moved vias to the balls
for n, e in (('D3', ([(79.27, 33.8), (81.225, 33.8), (81.625, 33.4)], [(79.27, 34.2), (80.825, 34.2)])), ('FCO', ([(79.27, 35.0), (80.825, 35.0)], [(79.27, 35.4), (81.225, 35.4), (81.625, 35.0)])), ('DCO', ([(79.27, 35.8), (80.825, 35.8)], [(79.27, 36.2), (81.225, 36.2), (81.625, 35.8)]))):
    put_pair(n, *[fan((VX[n], YR[n] + s * .2), YR[n] + s * h, 1, .15) + [(79.175, YR[n] + s * h)] + e[i] for i, s in enumerate((-1, 1))], 'F.Cu')
def supplies(b):
    # C241 0.28 mm lower, its ground pad on a via of its own; the oscillator's 3.3 V from one through via through C241; the In1 feed of 3.3 V goes
    G_, S3 = 'GND', '+3V3'
    def inside(t, x0, y0, x1, y1): return all(x0 < q[0] < x1 and y0 < q[1] < y1 for q in (PT(t.GetStart()), PT(t.GetEnd())))
    for t in list(b.GetTracks()):
        n, l = t.GetNetname(), L(t.GetLayer())
        if n == S3 and t.Type() != VT and (l == 'In1.Cu' and inside(t, 97.4, 39.7, 103.8, 46.8) or l == 'F.Cu' and inside(t, 97.4, 39, 100.2, 41.1)): off(t)
        elif n == G_ and t.Type() != VT and l == 'F.Cu' and inside(t, 98.5, 39.8, 102.0, 40.75): off(t)
    for q in ((97.5, 39.78), (99.0, 41.03), (103.65, 46.67)): novia(S3, q)
    fp('C241').Move(pcbnew.VECTOR2I(0, 280000)); fvia(G_, at('C241.2'), .4); fvia(S3, (99.25, 40.7), .4)
    track(S3, 'F.Cu', ['Y201.1', (99.25, 40.7), (99.25, at('C241.1')[1]), 'C241.1'], .32); track(S3, 'F.Cu', ['C241.1', (98.55, 39.05), 'Y201.4'], .32); track(G_, 'F.Cu', ['Y201.2', (102.66, 40.7)], .32)
    novia(G_, (73.55, 37.45)); fvia(G_, (73.95, 37.45), .4)
    for t in list(b.GetTracks()):
        if t.GetNetname() == G_ and t.Type() != VT and (L(t.GetLayer()) == 'B.Cu' and inside(t, 73.5, 37.4, 74.3, 37.5) or L(t.GetLayer()) == 'In6.Cu' and inside(t, 101.3, 40.3, 102.8, 40.7)): off(t)
    track(G_, 'B.Cu', [(74.1925, 37.45), (73.95, 37.45)], .32); track(G_, 'In6.Cu', [(101.425, 40.4), (102.51, 40.4), (102.66, 40.55)], .1)
    novia(G_, (72.15, 32.9)); fvia(G_, (72.15, 32.395), .4)
    for t in list(b.GetTracks()):
        if t.GetNetname() == G_ and t.Type() != VT and (L(t.GetLayer()) == 'B.Cu' and inside(t, 71.6, 32.8, 72.3, 33.6) or L(t.GetLayer()) == 'In6.Cu' and inside(t, 72.0, 32.8, 74.7, 34.6)): off(t)
    track(G_, 'B.Cu', [(71.7375, 33.55), (71.7375, 32.395), (72.15, 32.395)], .2); track(G_, 'In6.Cu', [(74.662, 34.55), (72.15, 34.55), (72.15, 32.395)], .1)
MI = dict(D0='D7', D1='D6', D2='D5', D3='D4', FCO='DCO', DCO='FCO', D4='D3', D5='D2', D6='D1', D7='D0')
def clean(p):
    o = []
    for c in p:
        if o and math.dist(o[-1], c) < 2e-3: continue
        while len(o) > 1 and abs((o[-1][0] - o[-2][0]) * (c[1] - o[-1][1]) - (o[-1][1] - o[-2][1]) * (c[0] - o[-1][0])) < 1e-4 * math.dist(o[-1], c) * max(1, math.dist(o[-1], o[-2])): o.pop()
        o.append(c)
    return o
if __name__ == '__main__':
    b = load(sys.argv[1]); I1, F0, B0 = 'In1.Cu', 'F.Cu', 'B.Cu'
    ends = collections.defaultdict(list)
    for t in b.GetTracks():
        if t.Type() == VT and short(t.GetNetname()).startswith(('SA_D', 'SB_D', 'SA_FCO', 'SB_FCO', 'SA_CLK', 'SB_CLK')): ends[short(t.GetNetname())].append(PT(t.GetPosition()))
    H, ALT = [{n: {l: [clean(p) for p in ps] for l, ps in d.items()} for n, d in g.items()} for g in (G, ALT)]
    MV = {n: (75.35 if 'FCO' not in n else 74.85, VX[n[3:5].replace('P', '').replace('N', '') + n[5:6] if False else ('FCO' if 'FCO' in n else 'DCO' if 'DCO' in n else 'D3')], None) for n in ('SA_DP3', 'SA_DN3', 'SA_FCO_P', 'SA_FCO_N', 'SA_DCO_P', 'SA_DCO_N')}
    for n in list(H):                                 # the mirror: which net of the right half ends at the mirrored ADC via
        if 'CLK' in n: continue
        q = H[n][I1][0][0]; r = (2 * AX - q[0], q[1]); m = min(((math.dist(r, e), k) for k, es in ends.items() if k.startswith('SB') for e in es)); assert m[0] < .012, (n, m); m = m[1]
        H[m] = {l: [[(round(2 * AX - x, 4), y) for x, y in p] for p in ps] for l, ps in ALT.get(n, H[n]).items()}
        for l, ps in H[m].items():
            for p in ps:
                for i in (0, -1):
                    e = min(ends[m] + [at('U201.' + pd.GetNumber()) for pd in fp('U201').Pads() if short(pd.GetNetname()) == m], key=lambda e: math.dist(e, p[i]))
                    if math.dist(e, p[i]) < .02:
                        j = 1 if i == 0 else -2; d = (p[i][0] - p[j][0], p[i][1] - p[j][1])
                        if abs(d[1]) > 9 * abs(d[0]) and len(p) > 2: p[j] = (e[0], p[j][1])
                        p[i] = e
        if n in MV: MV[m] = (2 * AX - MV[n][0], 2 * AX - MV[n][1], None)
    q = H['SB_DN3'][I1][0]; q[-2:] = [(89.945, 33.4), (89.945, 34.2), (89.625, 34.2)]; q = H['SB_DP3'][I1][0]; q[-3:] = [(90.155, 33.9), (90.155, 35.0), (89.625, 35.0)]
    H['SB_CLK_P'] = {I1: [[(90.425, 31.8), (90.425, 29.3), (107.315, 29.3), (107.4, 29.385), (107.6, 29.385)]]}; H['SB_CLK_N'] = {I1: [[(90.025, 31.45), (90.025, 29.09), (109.2, 29.09)]]}
    LL = [(n, l, p) for n, d in H.items() for l, ps in d.items() for p in ps]; u = fp('U201').GetCourtyard(pcbnew.F_CrtYd).BBox(); UB = [z / 1e6 for z in (u.GetLeft(), u.GetTop(), u.GetRight(), u.GetBottom())]; inU = lambda a, c, r: max(a[0], c[0]) + r > UB[0] and min(a[0], c[0]) - r < UB[2] and max(a[1], c[1]) + r > UB[1] and min(a[1], c[1]) - r < UB[3]
    hit = collections.defaultdict(set)
    vias = [(n, PT(t.GetPosition())) for n in () for t in ()]
    for o in list(b.GetTracks()) + list(b.GetPads()):
        m = short(o.GetNetname())
        for l in (I1, F0):
            L_ = b.GetLayerID(l)
            if not o.IsOnLayer(L_) or m in H and (o.Type() != VT and o.Type() != pcbnew.PCB_PAD_T or m in MV and o.Type() == VT and abs(o.GetPosition().x / 1e6 - MV[m][0]) < .02): continue
            sh = o.GetEffectiveShape(L_); q = o.GetBoundingBox(); bb = [z / 1e6 for z in (q.GetLeft(), q.GetTop(), q.GetRight(), q.GetBottom())]
            for n, k, p in LL:
                if k != l or n == m: continue
                for a, c in zip(p, p[1:]):
                    if max(a[0], c[0]) + .3 < bb[0] or min(a[0], c[0]) - .3 > bb[2] or max(a[1], c[1]) + .3 < bb[1] or min(a[1], c[1]) - .3 > bb[3]: continue
                    lim = .1 if inU(a, c, .045) and inU(bb[:2], bb[2:], 0) else .2; s = pcbnew.SHAPE_SEGMENT(V(a), V(c), 90000)
                    if sh.Collide(s, round(lim * 1e6) - 1500): hit[n, m, l, o.GetClass()].add((round(bb[0] / 2 + bb[2] / 2, 2), round(bb[1] / 2 + bb[3] / 2, 2)))
    for z, s in sorted(hit.items()): print(*z, sorted(s)[:3])
    for i, (n, l, p) in enumerate(LL):
        for m, k, q in LL[:i]:
            if k != l or m == n: continue
            g, a, c, d, e = min((sd(a, c, d, e), a, c, d, e) for a, c in zip(p, p[1:]) for d, e in zip(q, q[1:])); own = sorted((n.replace('DN', 'DP').replace('_N', '_P'), m.replace('DN', 'DP').replace('_N', '_P'))); lim = .1 if own[0] == own[1] or inU(a, c, 0) and inU(d, e, 0) else .2
            if g - .09 < lim - 2e-3: print('close', l, n, m, '%.3f' % (g - .09), a, c, d, e)
    RR = {}
    for n in H:
        m = n.replace('DP', 'DN') if 'DP' in n else n.replace('_P', '_N')
        if n == m: continue
        for l in H[n]: r = SB.radii(H[n][l][0], H[m][l][0], .4, .3); RR[n, l], RR[m, l] = r
    print(len(LL), 'lines, corners', sum(len(p) - 2 for _, _, p in LL))
    if len(sys.argv) > 2:
        for t in list(b.GetTracks()):
            n = short(t.GetNetname())
            if n in H and t.Type() != VT and L(t.GetLayer()) == I1: off(t)
            if n in MV:
                if t.Type() == VT and abs(PT(t.GetPosition())[0] - MV[n][0]) < .02: off(t); micro(n, (round(MV[n][1], 4), PT(t.GetPosition())[1]), True)
                elif t.Type() != VT and L(t.GetLayer()) == F0 and all(72 < q[0] < 101.5 for q in (PT(t.GetStart()), PT(t.GetEnd()))): off(t)
        for n, l, p in LL: track(n, l, p, .09, RR[n, l][1:])
        if '--again' not in sys.argv: supplies(b)          # --again: the pairs once more on the finished board, after memory.py
        done(sys.argv[2])
