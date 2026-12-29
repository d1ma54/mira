#!/usr/bin/env python3
"""left_2912.py IN OUT : the corner of U101-U105 (29.12.2026, asked by the project manager: everything of the walk "Power" straight, vias in the pads, no long lines).
+5 V: FB103 -> C106 -> (U105 and U102 below) -> D103 -> C105 -> C140 in one straight line; U101 gets a straight branch into C120, C121, pin 4. R110, R113 (0402) stand at the EN pins, no lines on
In6 any more. C122, C123 (0603) stand over the output pad of L101. The tantalum C142 is the first capacitor at U105, C141 = 1 uF behind it (AMS1117: frequency compensation by a tantalum)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lay import *; import lay
b = load(sys.argv[1]); X = 27.565; Y0 = 39.188; J = 'Net-(FB103-Pad1)'
for n in ('+5V', '+1V1', '+1V8', 'Net-(U101-EN)', 'Net-(U102-EN)'): wipe(n, 20.2, 27.3 if n == '+5V' else 23, 34.8, 45.2)
wipe('+5V', 27.5, 27.1, 27.6, 32.1); wipe('+3.3VA', 21, 26, 37.3, 45, ('F.Cu', 'In1.Cu')); wipe(J, 20.5, 38.8, 26.6, 41.1); wipe('GND', 20.2, 23.3, 34.9, 42.6, ('F.Cu', 'B.Cu')); wipe('GND', 34.9, 28, 38.2, 38.1, ('F.Cu', 'B.Cu')); wipe('+3V3', 35.6, 29.3, 39.9, 32.8, ('B.Cu',), False)
[off(t) for t in list(b.GetTracks()) if short(t.GetNetname()) == 'GND' and t.Type() != VT and L(t.GetLayer()) == 'B.Cu' and near(P(t.GetStart()), (36.865, 37.945), .3)]
area(J, 'F.Cu', (21.7, 39.5), None); area('+1V1', 'B.Cu', (26, 42), None)
# parts
for r in ('R110', 'R113'): swapfp(r, 'R_0402_1005Metric')
for r in ('C122', 'C123', 'C126', 'C127'): swapfp(r, 'C_0603_1608Metric')
swapfp('C141', 'C_0402_1005Metric', '1u'); XT = 29.715
pin('U105', '3', (XT, Y0)); T = XT + 6.3; pin('C106', '1', (X, Y0)); pin('FB103', '2', (X, 40.88)); pin('D103', '1', (X, 33.55)); pin('C105', '1', (X, 31.35)); pin('C140', '1', (X, 29.35))
put('C120', '1', (21.2, 36.913), 'U'); pin('C124', '1', (X, 33.55)); put('R110', '2', (27.265, 39.14), 'D'); put('R113', '2', (31.98, Y0), 'R')
G = 27.8; put('C122', '1', (G, 43.95), 'U'); put('C123', '1', (29.76, 43.95), 'U')      # 2 x 22 uF as in table 4 of the TLV62569 data sheet; the ground pads stand over the gaps between the pads of L101, L102
put('C126', '1', (31.785, 42.8), 'R', True); put('C127', '1', (31.785, 41.33), 'R', True)
put('C142', '1', (T, 32.14), 'L'); put('C141', '1', (T, 28.5), 'R'); place('C130', 36.29, 30.965)
# +5 V
track(J, 'F.Cu', [(25.2, 40.9), 'FB103.1'], .64) if 0 else None; fvia(J, at('FB103.1'))
for p in (('FB103.2', 'C106.1'), ('C106.1', 'D103.1'), ('D103.1', 'C105.1'), ('C105.1', 'C140.1')): track('+5V', 'F.Cu', p, .64)
track('+5V', 'F.Cu', ['C106.1', 'U105.3'], .64); track('+5V', 'F.Cu', ['U105.3', 'R113.1'], .3); fvia('+5V', at('R113.1'))
track('+5V', 'F.Cu', [(X, 36.913), 'C120.1'], .5); [fvia('+5V', at(r)) for r in ('C120.1', 'C124.1', 'C140.1')]
track('+5V', 'B.Cu', ['C120.1', 'C121.1'], .43); track('+5V', 'B.Cu', ['C121.1', 'U101.4'], .43); track('+5V', 'B.Cu', ['C124.1', 'C125.1'], .43); track('+5V', 'B.Cu', ['C125.1', 'U102.4'], .43)
track('+5V', 'In6.Cu', ['C140.1', (X, 26.9)], .21)
for u, r in (('U101', 'R110'), ('U102', 'R113')): track(f'Net-({u}-EN)', 'B.Cu', [(at(u + '.1')[0], at(r + '.2')[1]), r + '.2'], .16)
# U101 starts from +3.3 V: ECP5 wants VCCIO before or together with VCC (family data sheet 2.14.2, FPGA-TN-02038 part 4)
next(p for p in fp('R110').Pads() if p.GetNumber() == '1').SetNet(netof('+3V3')); x, y = at('R110.1'); micro('+3V3', (x, y)); micro('+3V3', at('U103.1'))
track('+3V3', 'In6.Cu', ['U103.1', (28.2, at('U103.1')[1]), (28.2, y), (x, y)], .12, [.5, .5])
# +1.1 V, +1.8 V and their feedback
track('+1V1', 'F.Cu', ['C122.1', 'C123.1'], .8); fvia('+1V1', at('C122.1'), .45); track('+1V1', 'B.Cu', [(at('L101.2')[0], 43.95), 'C122.1'], .4)
a = at('R111.1'); l = at('L101.2'); track('+1V1', 'In6.Cu', [a, (l[0], a[1] + l[0] - a[0]), l], .12, .3); micro('+1V1', a); micro('+1V1', l)
wipe('DAC_CLK0', 26.5, 40.9, 26.95, 44.7, ('In6.Cu',), False)
for n, x0 in (('DAC_CLK0', 26.85), ('DAC_CLK8', 30.75)):
    for t in b.GetTracks():
        if short(t.GetNetname()) == n and t.Type() != VT and L(t.GetLayer()) == 'In6.Cu':
            if abs(P(t.GetEnd())[0] - x0) < .01 and P(t.GetStart())[0] > 60: t.SetEnd(V((x0 + 1.05, P(t.GetEnd())[1])))
            elif abs(P(t.GetStart())[0] - x0) < .01 and P(t.GetEnd())[0] > 60: t.SetStart(V((x0 + 1.05, P(t.GetStart())[1])))
track('DAC_CLK0', 'In6.Cu', [(27.9, 41.0), (27.25, 41.0), (27.25, 44.0), (26.7, 44.55), (26.7, 44.6)], .1, [.3, .3])
novia('DAC_CLK8', (30.6, 42.8)); wipe('DAC_CLK8', 30.5, 41.3, 30.9, 42.9, ('In6.Cu',), False); wipe('DAC_CLK8', 30.5, 42.7, 32.0, 44.2, ('In1.Cu',), False); q = (30.79, 42.99); fvia('DAC_CLK8', q, .4)
track('DAC_CLK8', 'In6.Cu', [(31.8, 41.38), (q[0], 41.38), q], .1, [.3]); track('DAC_CLK8', 'In1.Cu', [q, (31.956, 44.156)], .1)
wipe('Net-(U403B-+)', 24.9, 43.5, 29.1, 44.7, ('In1.Cu',), False); track('Net-(U403B-+)', 'In1.Cu', [(24.95, 43.6), (25.8, 44.45), (28.89, 44.45), (29.04, 44.6)], .1)
track('+1V8', 'F.Cu', ['C126.1', 'C127.1'], .8); fvia('+1V8', at('C126.1')); a = at('R114.1'); track('+1V8', 'B.Cu', [a, (32.0, a[1]), (33.55, a[1] + 1.55), (33.55, 39.8), (31.785, 41.565), 'L102.2'], .12, [.3, .5, .5, .3]); area('+1V1', 'In4.Cu', (30, 43), [(24.6, 23.7), (90.7, 23.7), (90.7, 27.2), (39.2, 27.2), (39.2, 45.0), (27.35, 45.0), (27.35, 40.8), (24.6, 40.8)])
# 3.3 V for the DACs: tab -> tantalum -> 1 uF -> one via -> In1 -> area on In3
track('+3.3VA', 'F.Cu', [(T, 36.888), 'C142.1'], .43); track('+3.3VA', 'F.Cu', [(XT, 36.888), (T, 36.888)], .8); track('+3.3VA', 'F.Cu', ['C142.1', 'C141.1'], .43); fvia('+3.3VA', at('C141.1'))
track('+3.3VA', 'In1.Cu', ['C141.1', (23.3, 28.5), (23.3, 44.25), (22.1, 44.25)], .7, [1.0, .8]); fvia('+3.3VA', (22.1, 44.25))
# +3.3 V into U103: one line with one bend, C130 on it; EN from pin 1 between the rows of pins as at U104
track('+3V3', 'B.Cu', [(39.8, 29.4), (35.815, 29.4), (35.815, 32.788)], .3, [1.0]); track('+3V3', 'B.Cu', ['U103.1', (35.815, 33.92), (37.715, 33.92), 'U103.3'], .3, [.35, .35])
# +2.5 V
wipe('+2V5', 35.7, 34.9, 35.9, 38.0, ('B.Cu',), False); track('+2V5', 'B.Cu', ['U103.5', 'C131.1'], .3); track('+2V5', 'B.Cu', ['C131.1', 'C132.1'], .3)
# +2.8 V: C134 has its ground via in the pad, the chain clear line on In6 goes round it
wipe('SRL_CLR_N', 34.2, 43.2, 38.4, 44.7, ('In6.Cu',), False); track('SRL_CLR_N', 'In6.Cu', [(34.275, 43.35), (38.375, 43.35), (38.375, 44.65)], .1, [.5]); novia('GND', (37.0, 42.6)); wipe('GND', 36.9, 42.5, 37.8, 44.6, ('B.Cu',), False); fvia('GND', at('C134.2'))
# ground: a via in the middle of the pad wherever the other side allows it
for q in ('C105.2', 'C140.2', 'D103.2', 'C120.2', 'C124.2', 'C126.2', 'U105.1', 'C142.2', 'C141.2'): fvia('GND', at(q))
[fvia('GND', at(q), .4) for q in ('C122.2', 'C123.2', 'R112.2', 'R115.2', 'C130.2', 'C131.2')]; fvia('GND', at('U101.2')); fvia('GND', (29.735, 40.45))
track('GND', 'F.Cu', ['C106.2', 'U101.2'], .5); track('GND', 'B.Cu', ['C130.2', (at('C130.2')[0], 32.788)], .3)
for u, c in (('U101', 'C121'), ('U102', 'C125')): x, y = at(u + '.2'); track('GND', 'B.Cu', [c + '.2', (x, at(c + '.2')[1]), u + '.2'], .3, [.5])
track('GND', 'B.Cu', ['U102.2', (29.735, 40.45)], .4); track('GND', 'F.Cu', ['C126.2', 'C127.2'], .64)
track('GND', 'B.Cu', ['C132.2', (at('C131.2')[0], at('C132.2')[1]), 'C131.2'], .3, [.4]); track('GND', 'B.Cu', [(36.865, at('C132.2')[1]), 'U104.2'], .3)
fields(C141='C52923', C142='C11366', C122='C59461', C123='C59461', C126='C59461', C127='C59461', R110='C25741', R113='C25741'); fp('C142').SetValue('22u tant.')
nodrops(20, 23.3, 38.6, 45.4); done(sys.argv[2])
