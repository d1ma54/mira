#!/usr/bin/env python3
"""clock_mem_3012.py IN OUT : generator Y201 and memory U219 (30.12.2026, walk "Starting the FPGA").
The ground of C241 reached the plane over 8.5 mm of 0.1 mm track and two layers, because the slow line PB_SDI ran between the capacitor and the generator.
PB_SDI now runs along the clock line, above the generator; C241 joins pin 4 and pin 2 of Y201 on the front only.
U219, R211-R213, R235, R236, C259: +3V3 was a chain of loops, now one bar; the vias of the lines stand in the middle of the pads."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lay import *
b = load(sys.argv[1]); G, V3, B, F, I1, I6 = 'GND', '+3V3', 'B.Cu', 'F.Cu', 'In1.Cu', 'In6.Cu'
# generator
S = 'PB_SDI'; cut(S, 92.8, 37.85, 101.2, 40.45, F); track(S, F, [(92.849, 39.35), (98.25, 39.35), (99.35, 38.25), (100.3, 38.25), (100.65, 37.9)], .1, .4)
O = short(next(p for p in fp('Y201').Pads() if p.GetNumber() == '3').GetNetname())
wipe(G, 97.0, 39.2, 102.3, 41.4, (F, I1), False); novia(G, (97.05, 39.8), (98.25, 40.85)); wipe(V3, 97.4, 38.7, 100.2, 40.9, (F,), False); wipe(V3, 98.75, 40.75, 98.9, 40.9, (I1,)); cut(O, 102.2, 37.2, 102.3, 38.8, F)
shift('Y201', 0, .2); place('C241', 98.65, 40.0); assert near(at('C241.1'), (98.65, 39.68), .02) or near(at('C241.2'), (98.65, 39.68), .02)
if at('C241.1')[1] > at('C241.2')[1]: place('C241', 98.65, 40.0, 270)
track(O, F, ['R221.1', 'Y201.3'], .1); micro(V3, (98.85, 40.9), True); track(V3, I1, [(98.85, 40.8), (98.95, 40.9)], .1) if 0 else None
track(V3, F, [(97.5, 39.9), (97.72, at('C241.1')[1]), 'C241.1', (98.65 + at('C241.1')[1] - at('Y201.4')[1], at('Y201.4')[1]), 'Y201.4'], .1, .2)
track(V3, F, [(98.85, 40.9), (99.05, 40.7), 'Y201.1'], .1, .2)
track(G, F, ['C241.2', (98.92, at('C241.2')[1]), (99.365, 39.875), (101.0, 39.875), (101.825, 40.7), 'Y201.2'], .15, (.3, .3, .4, .4))
# memory
D, C, K0, TDO, TDI, TMS = 'I2C_SDA', 'I2C_SCL', 'SLOT_ID0', *('Net-(J201-%s)' % s for s in ('TDO', 'TDI', 'TMS'))
for r, x, y in (('R235', 76.15, 33.25), ('R236', 76.15, 34.05), ('C259', 76.15, 35.05)): place(r, x, y)
for r, x in (('R213', 72.7), ('R212', 74.02), ('R211', 75.34)): place(r, x, 36.31, 90); assert abs(at(r + '.1')[0] - x) < .01; at(r + '.1')[1] > at(r + '.2')[1] or place(r, x, 36.31, 270)
wipe(V3, 71.7, 33.3, 75.9, 36.75, (B,)); cut(V3, 75.1, 35.7, 82.4, 35.9, I6); wipe(V3, 75.1, 35.7, 75.2, 35.9)
track(V3, I6, [(82.368, 35.8), (75.83, 35.8), 'C259.1'], .1, .4); micro(V3, at('C259.1')); track(V3, B, ['R235.1', 'C259.1'], .1); track(V3, B, ['C259.1', 'U219.8'], .2)
y = at('R211.1')[1]; track(V3, B, ['U219.8', (at('U219.8')[0], y)], .2); track(V3, B, ['R211.1', 'R213.1'], .2)
cut(K0, 70.5, 35.1, 81.1, 40.1, B); track(K0, B, ['R232.2', (71.6, 35.2)], .1); track(K0, B, ['R232.2', (70.57, 35.72), (72.0, 37.15), (78.1, 37.15), (81.004, 40.054)], .1, .4)
cut(TDO, 72.4, 34.7, 73.2, 36.3, B, ) ; cut(TDO, 72.4, 34.7, 73.2, 35.8, I6); novia(TDO, (72.425, 35.7)); track(TDO, I6, [(73.125, 34.793), (73.125, at('R213.2')[1] - .425), 'R213.2'], .09, .3); micro(TDO, at('R213.2'))
cut(TDI, 73.9, 32.0, 74.1, 36.3, I6); novia(TDI, (74.025, 36.2)); track(TDI, I6, [(74.025, 32.057), (74.025, at('R212.2')[1])], .16); micro(TDI, (74.025, at('R212.2')[1]))
cut(TMS, 75.5, 29.8, 77.3, 36.3, B); track(TMS, B, ['J201.6', (77.225, 30.4), (77.225, 35.59), (76.825, at('R211.2')[1]), 'R211.2'] if 0 else [(77.225, 29.9), (77.225, at('R211.2')[1] - .4), (76.825, at('R211.2')[1]), 'R211.2'], .09, .3)
# I2C and ground of U219 on In6
wipe(D, 74.5, 32.8, 76.65, 33.7, (B,), False); wipe(D, 76.3, 31.9, 78.3, 33.5, (I6,), False); novia(D, (76.45, 33.4)); micro(D, at('U219.5')); micro(D, at('R235.2'))
track(D, I6, ['U219.5', (75.95, 33.55), (76.25, 33.25), 'R235.2', (76.966, 33.25), (78.283, 31.933)], .1, (.2, .2, 0, .3))
wipe(C, 74.6, 32.1, 78.6, 34.4, (B, I6), False); novia(C, (76.7, 34.05), (77.725, 33.225)); micro(C, at('R236.2')); micro(C, (77.625, 33.125))
track(C, I6, ['U219.6', 'R236.2', (76.7, 34.05), (78.55, 32.2), (80.301, 32.2)], .1, (0, .1, .4)) if 0 else track(C, I6, ['U219.6', (76.7, 34.05), (78.55, 32.2)], .1, .3)
track(C, B, [(77.625, 33.125), (77.725, 33.225)], .1)
wipe(G, 74.6, 33.2, 80.0, 35.3, (B, I6), False); novia(G, (75.275, 34.55), (76.825, 34.85)); micro(G, at('U219.7')); micro(G, at('C259.2'))
track(G, I6, ['U219.7', (75.97, 34.55), 'C259.2'], .1, .3); track(G, I6, ['C259.2', (78.27, 33.25), (79.925, 33.25)], .1, .4)
print(at('C259.2'), at('U219.7'), at('R235.2'), at('R236.2'))
done(sys.argv[2])
