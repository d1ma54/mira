#!/usr/bin/env python3
"""caps_2912.py IN OUT : capacitors that DRC calls joined but that did not work for their pin (29.12.2026, found by measuring the copper from every supply pin to its capacitor and to the ground planes).
C310 stood 3.6 mm from pin 23 (VDRIVE) of U301 and reached it only through the power layer; C240 had no track to pin 8 of U202 next to it (12 mm round);
C563 was 6-8 mm from pins 1 and 4 of U501; the ground of C307, C308 and C460 reached the ground planes over 7-11 mm of 0.1 mm track."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lay import *
b = load(sys.argv[1]); G, V3, B, F, I6 = 'GND', '+3V3', 'B.Cu', 'F.Cu', 'In6.Cu'; D19, D21 = 'Net-(D419-K1{slash}A2)', 'Net-(D421-K1{slash}A2)'
# C310 at the via of pin 23
cut(V3, 50.9, 34.5, 53, 34.7, B); cut(G, 50.3, 34.5, 50.4, 36.0, B); novia(G, (50.35, 35.95)); novia(V3, (51.275, 28.7)); fvia(V3, (51.275, 28.7), .4); put('C310', '1', (51.275, 28.7), 'R'); fvia(G, at('C310.2'), .4)
# C240 straight to pin 8
track(V3, B, [at('C240.2'), (102.52, at('C240.2')[1]), at('U202.8')], .2)
# C460 straight into the pad under U401, beside the via of D418
cut(G, 56.6, 38.7, 61.5, 39.1, I6); track(G, B, [at('C460.2'), (58.2, 38.7), (61.4, 38.7)], .3, .3)
# the ground rail of D414, D415 carries C307, C308: 0.3 instead of 0.1, and a via of its own at C307
wipe(G, 56.4, 38.6, 57.0, 43.3, (B,), False); track(G, B, [at('D414.1'), (56.65, 43.1), (56.21, 43.1)], .3, .15); fvia(G, (56.575, 43.1), .4)
cut(D19, 55.9, 42.2, 56.5, 44.8, F); track(D19, F, [(56.0, 42.3), (56.125, 42.425), (56.125, 43.65), (56.4, 43.925), (56.4, 44.7)], .1, .2)
novia(D21, (55.9, 43.05)); micro(D21, (55.75, 43.2), True); cut(D21, 55.8, 43.0, 56.0, 44.8, F); track(D21, F, [(55.75, 43.2), (55.75, 44.55), (55.9, 44.7)], .1, .2); track(D21, 'In1.Cu', [(55.9, 43.05), (55.75, 43.2)], .1)
# C563 from the back, 6-8 mm of copper away, to the front right at the supply bar of pins 1, 4, 7, 8 of U501; three slow lines on In1 make room for its ground via
K5 = 'Net-(D510-K2)'; cut(G, 113.2, 33.9, 113.3, 34.8, B); put('C563', '1', (111.2, 31.99), 'U', True); fvia(G, at('C563.2'), .4); track(K5, F, [at('C563.1'), (111.2, 32.35)], .15)
def dodge(net, y, d, x0, x1):
    t = next(t for t in b.GetTracks() if short(t.GetNetname()) == net and t.Type() != VT and L(t.GetLayer()) == 'In1.Cu' and abs(P(t.GetStart())[1] - y) < .01 and abs(P(t.GetEnd())[1] - y) < .01 and min(P(t.GetStart())[0], P(t.GetEnd())[0]) < x0 and max(P(t.GetStart())[0], P(t.GetEnd())[0]) > x1)
    a, c = sorted((P(t.GetStart()), P(t.GetEnd()))); w = mm(t.GetWidth()); off(t); e = abs(d); track(net, 'In1.Cu', [a, (x0, y), (x0 + e, y + d), (x1 - e, y + d), (x1, y), c], w)
dodge('PB_SDI', 31.0, -.1, 110.5, 111.5); dodge('PB_SDOA', 31.55, .26, 110.3, 112.1); dodge('PB_BUSY', 32.05, .07, 110.1, 112.3)
# U202: ground only through 12 mm of 0.1 mm track into U501. The middle pad (now pin 9 of the symbol, GND) takes a through via and joins pin 4
for p in fp('U202').Pads():
    if p.GetNumber() == '9': p.SetNet(netof(G))
wipe(G, 96.7, 35.2, 97.6, 36.3, (B,), False); cut(G, 97.4, 34.0, 101.7, 36.3, I6); cut(G, 101.6, 34.0, 102.6, 34.2, B); cut(G, 102.5, 34.0, 103.2, 34.8, I6); cut(G, 103.1, 34.7, 106.5, 35.9, B)
novia(G, (97.475, 36.2), (101.625, 34.1), (102.525, 34.1), (103.175, 34.75)); track(G, B, [at('U202.4'), (98.4, at('U202.4')[1])], .3); fvia(G, (99.3, 37.3), .4)
# U219: pin 8 and C259 stood side by side on two parallel 10 mm lines; one straight track between them, one line gone
novia(V3, (75.83, 35.2)); cut(V3, 75.8, 35.1, 78.3, 36.9, I6); cut(V3, 78.2, 36.8, 84.9, 37.45, I6) if 0 else [off(t) for t in list(b.GetTracks()) if t.GetNetname() == V3 and t.Type() != VT and L(t.GetLayer()) == I6 and ((78.2 < P(t.GetStart())[0] < 78.4 and abs(P(t.GetStart())[1] - 36.85) < .01) or (84.0 < P(t.GetStart())[0] < 84.5 and P(t.GetStart())[1] < 37.0))]
track(V3, B, [(74.662, 35.1), (75.83, 35.1)], .15)
# 10 uF of the FPGA C223, C219, C220: ground bar 0.3 instead of 0.1
cut(G, 88.8, 42.9, 92.9, 43.85, B); track(G, B, [(88.825, 43.15), (92.45, 43.15), (92.45, 43.8), (92.825, 43.8)], .3, (.3, .3))
# ground vias of their own: U301 pin 26, FPGA capacitors C230, C208, C232, C217
fvia(G, (49.75, 30.77), .4); fvia(G, (89.99, 40.18), .4); track(G, B, ['C230.2', (89.61, 39.8), (89.99, 40.18)], .15)
# the lines of D512, D518, D519 crossed the bar at y 40.35 without a joint of their own
cut(K5, 123.0, 38.2, 123.2, 44.3, B); cut(K5, 120.6, 40.3, 125.56, 40.4, B); track(K5, B, [(123.1, 38.237), (123.1, 40.35), (123.1, 44.258)], .1); track(K5, B, [(120.65, 40.35), (123.1, 40.35), (125.55, 40.35)], .1)
done(sys.argv[2])
