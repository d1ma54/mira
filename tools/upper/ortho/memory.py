#!/usr/bin/env python3
"""memory.py IN OUT : I2C not longer than before the right-angle redraw (30.12.2026, asked by the project manager).
The calibration memory U219 with C259 and the empty places R235, R236 goes from the left side to the free place above the FPGA balls R7 and R8, beside the 3.3 V bar of R201..R204.
LINK_CLK changes its layer 2.2 mm lower, so SCL and SDA pass above it on a shorter way. R232..R234 stay."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'finish'))
import lay; from lay import *
b = load(sys.argv[1]); I1, I4, I6, B0, F0 = 'In1.Cu', 'In4.Cu', 'In6.Cu', 'B.Cu', 'F.Cu'; S = '{slash}'
MOSI, D6, D7, D3 = f'Net-(U201G-PB11B{S}D0_MOSI_IO0)', f'Net-(U201G-PB4B{S}D6_IO6)', f'Net-(U201G-PB4A{S}D7_IO7)', f'Net-(U201G-PB9A{S}D3_IO3)'
# ---- the old place goes
for n in ('I2C_SCL', 'I2C_SDA'):
    for t in list(b.GetTracks()):
        if short(t.GetNetname()) == n:
            q, r = P(t.GetStart()), P(t.GetEnd())
            if t.Type() == VT and q[0] < 77 or t.Type() != VT and (L(t.GetLayer()) == I6 or L(t.GetLayer()) == I4 and min(q[1], r[1]) < 28.5 or L(t.GetLayer()) == I4 and max(q[0], r[0]) < 101): off(t)
wipe('GND', 71.6, 32.3, 72.9, 33.8, (B0, I6)); wipe('GND', 72.1, 33.7, 74.7, 34.6, (B0, I6)); wipe('GND', 73.9, 36.6, 74.7, 37.5, (B0,))
wipe('+3V3', 74.6, 33.2, 76.1, 36.1, (B0,)); wipe('+3V3', 74.6, 36.0, 84.9, 37.45, (I6,), False)
cut('SLOT_ID1', 70.5, 34.5, 71.8, 34.6, B0); track('SLOT_ID1', B0, ['R233.2', (71.3, 34.55)], .1)
for t in list(b.GetTracks()):
    if short(t.GetNetname()) in ('SLOT_ID0', 'SLOT_ID2') and t.Type() != VT and L(t.GetLayer()) == B0 and max(P(t.GetStart())[0], P(t.GetEnd())[0]) < 72:
        q, r = P(t.GetStart()), P(t.GetEnd())
        if short(t.GetNetname()) == 'SLOT_ID0' or max(q[0], r[0]) > 70.6: off(t)
novia('SLOT_ID0', (71.8, 35.45))
for t in list(b.GetTracks()):
    if short(t.GetNetname()) == 'SLOT_ID0' and t.Type() != VT and L(t.GetLayer()) == F0 and abs(P(t.GetStart())[0] - 71.8) < .01 and abs(P(t.GetEnd())[0] - 71.8) < .01: off(t)
track('SLOT_ID0', F0, [(71.8, 39.0), (71.8, 37.5)], .1); fvia('SLOT_ID0', (71.8, 37.5), .4); track('SLOT_ID0', B0, [(71.8, 37.5), (71.8, 31.2), (76.8, 31.2)], .1, .5); micro('SLOT_ID0', (76.8, 31.2)); track('SLOT_ID0', B0, ['R232.2', (71.8, 35.35)], .1)
# ---- room for the pairs of the right converter: the clock of the oscillator 0.025 mm lower, the ground via of Y201 at its track
PC = f'Net-(U201F-PL23C{S}PCLKT7_0)'; novia(PC, (101.3, 38.5)); micro(PC, (101.3, 38.525), True)
for t in list(b.GetTracks()):
    if short(t.GetNetname()) == PC and t.Type() != VT and (L(t.GetLayer()) == I1 or abs(P(t.GetStart())[0] - 101.3) < .01 and abs(P(t.GetEnd())[0] - 101.3) < .01): off(t)
track(PC, F0, [(101.3, 37.2), (101.3, 38.525)], .16); track(PC, I1, [(101.3, 38.525), (99.8, 38.525), (99.8, 36.65)], .16, .8)
# ground of Y201: its via in line with the pad; R237 lies on the same straight line, the clear line runs through its other pad
novia('GND', (102.66, 40.55)); novia('GND', (101.425, 40.4)); fvia('GND', (102.66, 40.7), .4)
for t in list(b.GetTracks()):
    if short(t.GetNetname()) == 'GND' and t.Type() != VT:
        q, r = P(t.GetStart()), P(t.GetEnd())
        if L(t.GetLayer()) in (I6, B0) and min(q[0], r[0]) > 100.8 and max(q[0], r[0]) < 103.6 and 39.6 < min(q[1], r[1]) and max(q[1], r[1]) < 40.6: off(t)
wipe('SRR_CLR_N', 100.3, 40.2, 105.95, 41.9, (B0,), False); wipe('SRR_CLR_N', 100.3, 40.1, 100.4, 40.8, (B0,), False)
for t in list(b.GetTracks()):
    if short(t.GetNetname()) == 'SRR_CLR_N' and t.Type() != VT and L(t.GetLayer()) == B0 and abs(P(t.GetStart())[0] - 105.9) < .01 and abs(P(t.GetEnd())[0] - 105.9) < .01: off(t)
put('R237', '2', (100.99, 40.7), 'L'); track('GND', B0, ['R237.2', (102.66, 40.7), (103.575, 40.7), 'C240.1'], .32, [0, .4])
track('SRR_CLR_N', B0, [(100.35, 40.15), (100.35, 41.3), (105.9, 41.3), (105.9, 44.1)], .1, .4)
# ---- the parts at the new place: one row with R201..R204, the capacitor and the memory right after it
YB, Y2 = at('R204.1')[1], at('R204.2')[1]
for r, x in (('R235', 87.625), ('C259', 88.41), ('R236', 89.195)): put(r, '1', (x, YB), 'D')
place('U219', 91.76, 28.365, 180); print({p: at('U219.' + p) for p in '12345678'})
track('+3V3', B0, ['R204.1', 'R235.1', 'C259.1', 'R236.1'], .32); p8 = at('U219.8'); track('+3V3', B0, ['R236.1', (89.63, at('R236.1')[1]), (89.63, p8[1]), 'U219.8'], .2, .12)
p7, p4 = at('U219.7'), at('U219.4'); g = at('C259.2'); fvia('GND', g, .4); micro('GND', p7); track('GND', I6, [p7, (g[0], p7[1]), g], .1, .2); micro('GND', p4); track('GND', I6, [p4, (p4[0], 31.8), (92.825, 31.8)], .1, .3)
# ---- MOSI and D6 make room
for t in list(b.GetTracks()):
    n = short(t.GetNetname()); q, r = P(t.GetStart()), P(t.GetEnd())
    if n == MOSI and max(q[0], r[0]) < 97.2: off(t)
    elif n == D6 and (t.Type() == VT and q[0] > 93 or L(t.GetLayer()) == F0 or L(t.GetLayer()) == B0 and min(q[1], r[1]) > 27): off(t)
    elif n == D7 and max(q[0], r[0]) < 93.8 and (t.Type() == VT or L(t.GetLayer()) == F0 or L(t.GetLayer()) == B0 and max(q[1], r[1]) > 26.5): off(t)
    elif n == D3 and (t.Type() == VT and q[0] < 90 or t.Type() != VT and L(t.GetLayer()) == B0 and min(q[0], r[0]) < 95 or L(t.GetLayer()) == F0 and max(q[0], r[0]) > 88.55): off(t)
fvia(D3, (89.225, 33.0), .4); track(D3, F0, [(88.5, 33.3), (88.5, 33.0), (89.225, 33.0)], .1, .15); track(D3, B0, [(89.225, 33.0), (89.225, 32.35), 'R210.2'], .1, .4)
fvia(MOSI, (88.025, 30.25), .4); track(MOSI, F0, [(87.225, 31.8), (87.225, 30.25), (88.025, 30.25)], .1, .3); track(MOSI, B0, [(88.025, 30.25), (88.025, 29.65), 'R207.2'], .1, .3)
MISO = f'Net-(U201G-PB11A{S}D1_MISO_IO1)'
for t in list(b.GetTracks()):
    if short(t.GetNetname()) == MISO and t.Type() != VT and L(t.GetLayer()) == B0 and max(P(t.GetStart())[0], P(t.GetEnd())[0]) < 95.6: off(t)
track(MISO, B0, [(88.025, 31.8), (88.025, 30.29), 'R208.2'], .1, .9)
fvia(D6, (94.95, 28.62), .4); track(D6, F0, [(88.825, 32.6), (88.825, 32.15), (88.425, 32.15), (88.425, 29.2), (94.95, 29.2), (94.95, 28.62)], .1, [.15, .15, .6, .3])
track(D7, F0, [(88.825, 31.8), (88.825, 31.12), (90.3, 31.12), (90.3, 29.5), (95.55, 29.5), (95.55, 26.9)], .1, [.2, .4, .4, .6]); fvia(D7, (95.55, 26.9), .4); track(D7, B0, [(95.55, 26.9), (93.7, 26.9), (93.68, 25.3)], .1, .4); track(D6, B0, [(94.95, 28.62), (99.08, 28.62), (99.08, 27.6)], .1, .6)
# ---- LINK_CLK: the layer change 2.2 mm nearer to the balls
for n, x in (('LINK_CLK_P', 88.83), ('LINK_CLK_N', 89.62)):
    novia(n, (x, 28.5))
    for t in list(b.GetTracks()):
        q, r = P(t.GetStart()), P(t.GetEnd())
        if short(t.GetNetname()) == n and t.Type() != VT and (L(t.GetLayer()) == I1 or L(t.GetLayer()) == I4 and max(q[0], r[0]) < 100.4): off(t)
YL, XP, XN = 30.7, 88.825, 89.4; fvia('LINK_CLK_P', (XP, YL), .4); fvia('LINK_CLK_N', (XN, YL), .4)
track('LINK_CLK_P', I1, [(XP, 33.4), (XP, YL)], .09); track('LINK_CLK_N', I1, [(89.625, 33.4), (89.625, 32.45), (89.225, 32.45), (89.225, 31.1), (XN, 30.965), (XN, YL)], .09, [.2, .2, .1, .1])
track('LINK_CLK_P', I4, [(XP, YL), (XP, 31.25), (100.33, 31.25)], .09, .1); track('LINK_CLK_N', I4, [(XN, YL), (XN, 30.95), (100.33, 30.95)], .09, .22)
# ---- SB_CLK goes down to In1 right at the balls: D7 passes on the front
for n in ('SB_CLK_P', 'SB_CLK_N'):
    for t in list(b.GetTracks()):
        q, r = P(t.GetStart()), P(t.GetEnd())
        if short(t.GetNetname()) == n and max(q[0], r[0]) < 90.9 and (t.Type() != VT or q[1] < 31): off(t)
micro('SB_CLK_P', (90.425, 31.8), True); micro('SB_CLK_N', (90.025, 31.45), True)
track('SB_CLK_N', F0, [(89.625, 32.6), (90.025, 32.2), (90.025, 31.45)], .1, .2)
track('SB_CLK_P', I1, [(90.425, 31.8), (90.425, 29.3), (90.825, 29.3)], .09, .39); track('SB_CLK_N', I1, [(90.025, 31.45), (90.025, 29.09), (90.825, 29.09)], .09, .6)
# ---- the bus
SC, SD, XV = 29.35, 29.8, 87.625
fvia('I2C_SCL', at('R236.2'), .4); fvia('I2C_SDA', (XV, SD), .4); micro('I2C_SDA', at('R235.2')); micro('I2C_SDA', at('U219.5'))
track('I2C_SCL', I4, [(87.225, 32.6), (87.225, SC), (101.9, SC), (101.9, 48.75)], .1, [.45, .5]); track('I2C_SCL', I4, [(at('R236.2')[0], SC), 'R236.2'], .1); track('I2C_SCL', B0, ['R236.2', 'U219.6'], .1)
track('I2C_SDA', I4, [(88.025, 32.6), (XV, 32.2), (XV, SD)], .1, .3); track('I2C_SDA', I4, [(XV, SD), (101.6, SD), (101.6, 49.05)], .1, .5)
p5 = at('U219.5'); track('I2C_SDA', I6, [(XV, SD), 'R235.2'], .1); track('I2C_SDA', I6, [(XV, p5[1]), p5], .1)
# ---- slot number: one bundle on In6
novia_ = [t for t in b.GetTracks() if t.Type() == VT and short(t.GetNetname()) == 'SLOT_ID1' and near(P(t.GetPosition()), (81.2, 41.75))]; assert novia_
for t in list(b.GetTracks()):
    if short(t.GetNetname()) == 'SLOT_ID1' and t.Type() != VT and L(t.GetLayer()) == I6:
        q, r = P(t.GetStart()), P(t.GetEnd())
        if max(q[1], r[1]) < 42.8 and min(q[0], r[0]) > 72.05 and max(q[0], r[0]) < 83.3 or abs(q[1] - 36.75) < .002 and abs(r[1] - 36.75) < .002: off(t)
Y = dict(SLOT_ID0=27.53, SLOT_ID1=27.83, SLOT_ID2=28.13); X = dict(SLOT_ID0=81.0, SLOT_ID1=81.3, SLOT_ID2=81.6); XS = dict(SLOT_ID0=85.3, SLOT_ID1=85.6, SLOT_ID2=85.9); YT = dict(SLOT_ID0=27.015, SLOT_ID1=27.315, SLOT_ID2=27.615); XD = dict(SLOT_ID0=92.0, SLOT_ID1=91.7, SLOT_ID2=91.4)
START = dict(SLOT_ID0=[(76.8, 31.2), (81.0, 31.2)], SLOT_ID1=[(81.2, 41.75), (80.75, 41.75), (80.75, 32.7), (81.3, 32.7)], SLOT_ID2=[(81.2, 40.95), (81.6, 40.95)])
for i, n in enumerate(('SLOT_ID0', 'SLOT_ID1', 'SLOT_ID2')):
    p = at(f'U219.{i + 1}'); micro(n, p); t = START[n]; track(n, I6, t + [(X[n], Y[n]), (XS[n], Y[n]), (XS[n], YT[n]), (XD[n], YT[n]), (XD[n], p[1]), p], .1, ([.4, .4] if n == 'SLOT_ID0' else [.2, .2, .2, .2] if n == 'SLOT_ID1' else [.3, .4]) + [.2] * 9)
track('SLOT_ID1', I6, [(83.25, 42.75), (81.2, 42.75), (81.2, 41.75)], .1, .4); track('SLOT_ID1', I6, [(80.75, 36.75), (72.1, 36.75)], .1)
# ---- sampling clocks: the coupling capacitor of the N half stands straight under its pin, no loop to the side any more
CP, CN = 'Net-(U401-CLK+)', 'Net-(U401-CLK-)'; x0 = 64.38
wipe(CN, 63, 42.0, 64.5, 45, (F0, B0, I6)); wipe(CN, 63.5, 41.9, 64.5, 42.6, (F0, B0, I6)); wipe(CP, 64.9, 41.9, 65.55, 43.8, (F0,), False); wipe('SA_CLK_N', 64.1, 44.1, 64.3, 44.3, ()); wipe('SA_CLK_P', 65.6, 43.6, 65.8, 43.8, ())
put('C481', '2', (x0, 43.32), 'D'); put('C480', '2', (65.35, 43.665), 'R'); micro('SA_CLK_N', (x0, 43.96), True); micro('SA_CLK_P', (65.99, 43.665), True)
track(CN, F0, ['U401.9', (64.45, 42.6), (x0, 42.67), (x0, 43.32)], .1, .05); fvia(CN, (x0, 43.32), .4); track(CN, I6, [(x0, 43.32), (x0, 42.35)], .1); micro(CN, (x0, 42.35)); track(CN, B0, [(x0, 42.35), 'R480.2'], .1)
track(CP, F0, ['U401.10', (64.95, 43.665), (65.35, 43.665)], .1, .09); track(CP, F0, [(64.95, 42.8), (65.5, 42.8)], .1)
DD = 'Net-(D422-K1{slash}A2)'.replace('{slash}', S); wipe(DD, 63.3, 42.7, 64.9, 43.7, (B0,), False)
for t in list(b.GetTracks()):
    if short(t.GetNetname()) == DD and t.Type() != VT and L(t.GetLayer()) == B0 and (near(P(t.GetStart()), (73.1, 43.6)) and near(P(t.GetEnd()), (64.85, 43.6)) or near(P(t.GetStart()), (63.35, 43.2)) and near(P(t.GetEnd()), (61.55, 43.2))): off(t)
track(DD, B0, [(61.55, 43.2), (63.55, 43.2), (63.55, 42.8), (64.95, 42.8), (64.95, 43.6), (73.1, 43.6)], .1, [.2, .2, .3, .3])
CP, CN = 'Net-(U501-CLK+)', 'Net-(U501-CLK-)'
wipe(CN, 109.1, 28, 110.2, 33.2, (F0, B0)); wipe(CP, 108.4, 29, 108.8, 33.1, (F0,), False); wipe('SB_CLK_N', 109.3, 28.7, 109.5, 28.9, ()); wipe('SB_CLK_P', 107.8, 29.2, 108.0, 29.4, ())
put('C581', '2', (109.2, 29.73), 'U'); put('C580', '2', (108.24, 29.385), 'L'); micro('SB_CLK_N', (109.2, 29.09), True); micro('SB_CLK_P', (107.6, 29.385), True)
track(CN, F0, ['U501.9', (109.2, 29.73)], .1); fvia(CN, (109.2, 29.73), .4); track(CN, B0, ['R580.2', (109.27, 29.73), (109.2, 29.73)], .1)
track(CP, F0, ['U501.10', (108.7, 29.385), (108.24, 29.385)], .1, .15)
def tee(net, lay, q, along, out, r=.25):
    """T-joint at q rounded on both sides: along = 'x' / 'y' direction of the through line, out = unit vector of the branch"""
    for s in (1, -1): a = (q[0] + s * r, q[1]) if along == 'x' else (q[0], q[1] + s * r); track(net, lay, [a, q, (q[0] + out[0] * r, q[1] + out[1] * r)], .1, r)
tee('Net-(U401-CLK+)', F0, (64.95, 42.8), 'y', (1, 0)); tee('SLOT_ID1', I6, (80.75, 36.75), 'y', (-1, 0)); tee('SLOT_ID0', B0, (71.8, 35.35), 'y', (-1, 0)) if at('R232.2')[0] < 71.8 else tee('SLOT_ID0', B0, (71.8, 35.35), 'y', (1, 0))
tee('I2C_SDA', I6, (XV, at('U219.5')[1]), 'y', (1, 0)); tee('I2C_SCL', I4, (at('R236.2')[0], SC), 'x', (0, -1))
done(sys.argv[2])
