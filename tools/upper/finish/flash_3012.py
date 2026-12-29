#!/usr/bin/env python3
"""flash_3012.py IN OUT : the flash U202 (30.12.2026, walk "Starting the FPGA"). The pull-ups stood 5-7 mm away on tails and every line changed the layer 4-6 times.
Now all six lines leave the FPGA side by side on the back, each one runs through the pad of its resistor and on to the pin of the flash with at most one piece on In6.
R205 (pull-up of the clock) and R220 (33 Ohm in series) stand 7 mm from the ball, as the Lattice check list asks for the transmitter; before R220 stood at the flash end, after 20 mm."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lay import *
b = load(sys.argv[1]); G, V3, B, I6 = 'GND', '+3V3', 'B.Cu', 'In6.Cu'; N = lambda r: short(next(p for p in fp(r).Pads() if p.GetNumber() == '2').GetNetname())
IO0, IO1, IO2, IO3, CS, CLK = [N('R%d' % k) for k in (207, 208, 209, 210, 206, 220)]; CC = N('R205')
for n in (IO0, IO1, IO2, IO3, CS, CLK, CC):
    for t in list(b.GetTracks()):
        if short(t.GetNetname()) != n or t.Type() == VT and t.IsOnLayer(0) or t.Type() != VT and L(t.GetLayer()) not in (B, I6): continue
        off(t)
# supply of the old block and the thin loop over R205
wipe(V3, 97.2, 29.7, 102, 32.6, (B, I6)); wipe(V3, 101.6, 28.2, 101.8, 31.2, (I6,), False); wipe(V3, 92.4, 37.1, 101.8, 39.0, (B, I6)); wipe(V3, 92.4, 37.1, 94.3, 41.36, (B,), False)
# the slow line PB_SDOA straight past the flash, two vias less
S = 'PB_SDOA'; cut(S, 99.5, 34.6, 104.85, 36.85, I6); cut(S, 102.9, 36.0, 104.0, 36.2, B); cut(S, 103.9, 34.1, 104.85, 36.2, I6); novia(S, (102.95, 36.1), (103.95, 36.1), (104.8, 34.15))
track(S, I6, [(99.55, 34.65), (102.95, 34.65)], .1); micro(S, (102.95, 34.65)); track(S, B, [(102.95, 34.65), (103.8, 34.65), (104.3, 34.15), (104.8, 34.15), (105.0, 33.95)], .1, (.4, .4, .1))
# SB_SDIO 0.1 mm down: the via of pin 1 stands in the middle of its pad
D = 'SB_SDIO'; cut(D, 95.55, 38.5, 101.7, 39.36, I6); track(D, I6, [(95.613, 38.588), (96.475, 39.45), (101.4, 39.45), (101.646, 39.204)], .1, .3)
X2, X1 = 95.5, 96.14; Y = dict(IO0=29.65, IO1=30.29, CLK=31.25, IO3=32.35, CS=33.15, IO2=33.95); w = .1
for r, k in (('R208', 'IO1'), ('R210', 'IO3'), ('R206', 'CS'), ('R209', 'IO2')): place(r, (X1 + X2) / 2, Y[k])
place('R207', 97.1, Y['IO0'] + .32, 90); place('R205', 93.7, Y['CLK'] + .32, 90); place('R220', 94.85, Y['CLK'], 0)
# IO0: on the back all the way, over the flash into pin 5
novia(IO0, (88.375, 29.85)); cut(IO0, 87.2, 29.8, 88.4, 31.05, 'In1.Cu'); fvia(IO0, (88.375, Y['IO0']), .4); track(IO0, 'In1.Cu', [(87.225, 31.0), (87.225, 30.8), (88.375, Y['IO0'])], w, .3)
track(IO0, B, [(88.375, Y['IO0']), 'R207.2', (102.2, Y['IO0']), 'U202.5'], w, (0, .8))
# clock: ball, R205, R220, then between the pads and the middle of the flash into pin 6
track(CC, B, [(86.825, 33.8), (87.425, 33.2), (88.2, 33.2), (89.2, 32.2), (91.7, 32.2), (92.65, Y['CLK']), 'R205.2', 'R220.2' if N('R220') == CC else 'R220.1'], w, (.4, .4, .4))
track(CLK, B, ['R220.2' if N('R220') == CLK else 'R220.1', (101.5125, Y['CLK']), (101.5125, at('U202.6')[1] - .6875), 'U202.6'], w, (.8, .4))
# IO1, IO3, CS, IO2: back to the resistor, In6 from its pad to the pad of the flash
def drop(net, r, pre, post, q, R0=.4, R6=.4):
    track(net, B, pre + [r + '.2'], w, R0); micro(net, at(r + '.2')); track(net, I6, [r + '.2'] + post + [q], w, R6); micro(net, at(q))
x3, y3 = at('U202.3'); y2, y1 = at('U202.2')[1], at('U202.1')[1]; y7 = at('U202.7')[1]; xc, xi = 97.4, 98.3
drop(IO1, 'R208', [(88.025, 31.8), (89.535, Y['IO1'])], [(95.0, Y['IO1'] + .5), (95.0, 35.0), (96.0, 36.0), (96.0, y2 - .8)], 'U202.2')
drop(IO3, 'R210', [(88.425, 33.8), (88.825, 33.4), (92.0, 33.4), (92.85, Y['IO3'])], [(xi, Y['IO3'] + xi - X2), (xi, y7 - .6), (xi + .6, y7)], 'U202.7')
drop(CS, 'R206', [(87.225, 34.2), (91.9, 34.2), (92.75, Y['CS'])], [(xc, Y['CS'] + xc - X2), (xc, y1 - (xc - x3))], 'U202.1')
drop(IO2, 'R209', [(88.025, 35.0), (92.5, 35.0), (93.35, Y['IO2'])], [(x3, Y['IO2'] + x3 - X2)], 'U202.3')
# supply of the resistors: two bars on the back
track(V3, B, ['R208.1', 'R207.1', (97.9, Y['IO1'])], .2); fvia(V3, (97.9, Y['IO1']), .4)
track(V3, B, ['R205.1', (X1 - .0, at('R205.1')[1]), 'R210.1', 'R206.1', 'R209.1'], .1, (.3,)); track(V3, B, ['R206.1', (98.1, Y['CS']), (98.8, 32.45)], .2, .4); fvia(V3, (98.8, 32.45), .4)
done(sys.argv[2])
