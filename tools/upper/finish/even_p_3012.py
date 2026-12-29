#!/usr/bin/env python3
"""even_p_3012.py IN OUT : supply lines at the regulators and round the FPGA one even width = 80 % of their smallest pad (30.12.2026), after even_3012.py.
Here the full width did not fit until something moved: the 2.5 V behind FB201 got a new way (one straight line on the back instead of two layers and 0.1 mm between the balls),
the long 2.5 V line on In4 stands off its neighbours, C219-C223 stand 0.1 mm higher, C241 and the rows of R205/R220 0.1 mm lower/higher."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lay import *
b = load(sys.argv[1]); G, V3, B, F, I1, I4, I6 = 'GND', '+3V3', 'B.Cu', 'F.Cu', 'In1.Cu', 'In4.Cu', 'In6.Cu'; N = lambda r, k='2': short(next(p for p in fp(r).Pads() if p.GetNumber() == k).GetNetname())
# --- regulators
for t in b.GetTracks():
    if short(t.GetNetname()) == '+1V1' and L(t.GetLayer()) == B and t.Type() != VT and near(P(t.GetEnd()), (27.8, 43.95)): t.SetWidth(400000)   # the ring of the via is 0.45
cut('+1V8', 31.2, 34.8, 33.7, 43.0, B); track('+1V8', B, ['R114.1', (32.0, 34.95), (33.7, 36.65), (33.7, 39.9), (31.785, 41.815), 'L102.2'], .32, (.5, .5, .8, .5))
E1 = N('R110'); cut(E1, 25.6, 39.0, 27.4, 39.3, B); cut(V3, 27.2, 40.1, 27.75, 40.2, I6); novia(V3, (27.265, 40.16)); shift('R110', .05, 0)
micro(V3, at('R110.1')); track(V3, I6, [(27.7, 40.16), 'R110.1'], .2); track(E1, B, [(25.745, 39.14), 'R110.2'], .4)
cut('+1V1', 26.3, 34.9, 26.9, 43.0, I6); track('+1V1', I6, [(26.385, 34.95), (26.6, 34.95), (26.885, 35.235), (26.885, 42.885), (26.845, 42.925)], .2, (.2, .2))
K = 'DAC_CLK0'; cut(K, 26.6, 40.9, 27.95, 44.58, I6); track(K, I6, [(27.9, 41.0), (27.32, 41.0), (27.32, 43.93), (26.7, 44.55)], .1, .3)
# --- 2.5 V behind the bead FB201: C210, then one line on the back past the balls to C211; C212 over 2 mm of In6 below R202
V = N('FB201'); wipe(V, 81.5, 24.5, 88.2, 39.2, (B, I6), False); novia(V, (85.425, 30.05), (87.3, 27.95))
track(V, B, ['FB201.2', 'C210.1'], .64)
track(V, B, ['C210.1', (83.1, 25.14), (83.1, 30.1), (81.5, 31.7), (81.5, 35.675), 'C211.1'], .32, .6)
micro(V, (83.1, 29.7)); micro(V, (85.3, 29.7)); track(V, I6, [(83.1, 29.7), (85.3, 29.7)], .2)
track(V, B, [(85.3, 29.7), (85.3, 32.65), (86.22, 33.57), (86.22, 34.6), (86.62, 35.0), (87.225, 35.0), 'C212.1'], .32, (.5, .5, .3, .3, .3))
# --- 2.5 V from U103 on In4
Q = '+2V5'; wipe(Q, 38.6, 28.5, 80.5, 32.0, (I4,), False)
track(Q, I4, [(80.375, 28.65), (80.175, 28.85), (65.625, 28.85), (64.375, 30.1), (53.6, 30.1), (51.92, 31.78), (40.43, 31.78), (39.8, 31.15), (39.315, 31.15), (38.675, 31.79), (38.675, 31.85)], .32, (.2, .6, .6, .6, .6, .4, .4, .3))
# --- clock row of the flash 0.1 mm higher, supply bar of R205, R210, R206, R209
Y = 31.15; CC, CLK = N('R205'), N('R220'); cut(CC, 86.7, 31.1, 94.6, 33.9, B)
place('R205', 93.7, Y + .32); place('R220', 94.85, Y)
track(CC, B, [(86.825, 33.8), (87.425, 33.2), (88.2, 33.2), (89.2, 32.2), (91.7, 32.2), (92.75, Y), 'R205.2', 'R220.1'], .1, (.4, .4, .4, .4, .4))
wipe(CLK, 95.0, 31.0, 102.3, 36.6, (B,), False); track(CLK, B, ['R220.2', (101.5125, Y), (101.5125, at('U202.6')[1] - .6875), 'U202.6'], .1, (.8, .4))
cut(V3, 93.6, 31.7, 98.9, 34.0, B); track(V3, B, ['R205.1', (96.14, at('R205.1')[1]), 'R210.1', 'R206.1', 'R209.1'], .32, (.3,)); track(V3, B, ['R206.1', (98.1, at('R206.1')[1]), (98.8, 32.45)], .32, (.4,))
# --- 10 uF of the FPGA 0.1 mm higher: the via of TRIG_N stood too close to the bar
cut(G, 88.7, 42.9, 92.9, 43.85, B); box_ = lambda q: 83.5 < q[0] < 93.2 and 40.7 < q[1] < 43.75
up = lambda q: (q[0], round(q[1] - .1, 4)) if box_(q) else q
for r in ('C219', 'C220', 'C221', 'C222', 'C223'): shift(r, 0, -.1)
old = [t for t in b.GetTracks() if t.Type() != VT and short(t.GetNetname()) in (G, V3) and L(t.GetLayer()) == B and (box_(P(t.GetStart())) or box_(P(t.GetEnd())))]
for t in old:
    s, e = P(t.GetStart()), P(t.GetEnd()); mark(t.GetNetname(), s, e)
    if t.GetClass() == 'PCB_ARC':
        assert box_(s) and box_(e), (s, e); t.Move(pcbnew.VECTOR2I(0, -100000))
    else: t.SetStart(pcbnew.VECTOR2I(*[round(k * 1e6) for k in up(s)])); t.SetEnd(pcbnew.VECTOR2I(*[round(k * 1e6) for k in up(e)]))
    if short(t.GetNetname()) == V3 and s[0] > 88.5 and t.GetWidth() < 320000: t.SetWidth(320000)
track(G, B, [(88.825, 43.1), (92.45, 43.1), (92.45, 43.8), (92.825, 43.8)], .3, (.3, .3))
# --- generator
C1 = 98.55; cut(V3, 97.4, 38.9, 100.2, 40.95, F); cut(G, 98.5, 39.8, 102.3, 40.8, F); novia(V3, (97.5, 39.9), (98.85, 40.9)); cut(V3, 97.4, 39.8, 103.7, 46.75, I1)
place('C241', C1, 40.1); y1, y2 = at('C241.1')[1], at('C241.2')[1]; assert y1 < y2
micro(V3, (97.5, y1), True); track(V3, I1, [(97.5, y1), (y1 + 57.97, y1), (103.65, 45.68), (103.65, 46.7)], .2, (.4, .6))
track(V3, F, [(97.5, y1), 'C241.1', (C1 + y1 - 39.05, 39.05), 'Y201.4'], .32, (0, .3))
micro(V3, (99.0, 41.03), True); track(V3, F, [(99.0, 41.03), (99.33, 40.7), 'Y201.1'], .2, .2)
track(G, F, ['C241.2', (139.2 - y2, y2), (99.325, 39.875), (101.0, 39.875), (101.825, 40.7), 'Y201.2'], .15, (.3, .3, .4, .4))
# two ends left over from the old supply of the flash
cut(V3, 101.65, 38.5, 102.25, 39.06, B); novia(V3, (101.725, 28.25))
done(sys.argv[2])
