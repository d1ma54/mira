#!/usr/bin/env python3
"""fpga_caps_2912.py IN OUT : the 0201 capacitors under the FPGA (29.12.2026, asked by the project manager): every via stands in the middle of its pad.
Capacitors between two balls get the footprint C_0201_BallPitch0.8 (pads 0.50 x 0.40 with their middles 0.80 mm apart, gap 0.30 as in the
Murata land pattern), those with one ball move by 0.08 mm. GND, +2V5 and the PLL supply beside them are drawn again, straight."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import lay; from lay import *
b = load(sys.argv[1]); NEW = 'C_0201_BallPitch0.8'
two = dict(C204=(87.625, 39.0), C205=(86.425, 38.6), C206=(87.225, 36.2), C207=(86.425, 36.2), C211=(85.225, 39.0), C212=(88.025, 36.2), C215=(87.625, 37.4), C216=(85.225, 36.6), C224=(87.625, 39.8), C225=(86.025, 39.8), C226=(87.625, 38.2), C227=(85.225, 38.2), C228=(85.225, 37.4), C229=(88.825, 36.2))
one = dict(C208=(89.145, 39.0), C217=(89.145, 37.4), C230=(89.145, 39.8), C232=(89.145, 38.2), C231=(84.505, 39.8), C209=(85.625, 35.48), C218=(84.505, 35.8))
PLL = 'Net-(C210-Pad1)'
cut('GND', 84.0, 34.1, 85.7, 35.9, 'B.Cu'); cut('GND', 88.7, 36.5, 89.6, 39.9, 'B.Cu'); cut('GND', 84.0, 39.7, 86.5, 41.7, 'B.Cu')
cut('+2V5', 84.3, 35.7, 85.0, 37.8, 'B.Cu'); cut('+2V5', 87.9, 37.3, 89.0, 37.5, 'B.Cu'); 
cut(PLL, 84.8, 38.9, 85.0, 39.1, 'B.Cu'); cut(PLL, 87.2, 35.1, 88.1, 36.0, 'B.Cu'); cut(PLL, 86.8, 34.9, 87.3, 35.2, 'B.Cu')
for r, q in {**two, **one}.items():
    f = fp(r); a = f.GetOrientationDegrees(); s = {p.GetNumber(): p.GetNetname() for p in f.Pads()}
    if r in two:                                          # pads along the part: middle 0.40, length 0.50; paste and courtyard follow
        for p in f.Pads():
            z = p.GetFPRelativePosition(); g = 1 if z.x > 0 else -1; num = p.GetNumber()
            p.SetSize(pcbnew.VECTOR2I(500000 if num else 398000, 400000 if num else 360000)); p.SetFPRelativePosition(pcbnew.VECTOR2I(g * 400000 if num else g * 415000, 0))
        for g in f.GraphicalItems():
            if L(g.GetLayer()).endswith('Courtyard'): g.SetStart(f.GetPosition() + pcbnew.VECTOR2I(-780000, -350000) if a % 180 == 0 else f.GetPosition() + pcbnew.VECTOR2I(-350000, -780000)); g.SetEnd(f.GetPosition() + pcbnew.VECTOR2I(780000, 350000) if a % 180 == 0 else f.GetPosition() + pcbnew.VECTOR2I(350000, 780000))
        f.SetFPID(pcbnew.LIB_ID('MIRA', NEW))
    place(r, *q); assert s == {p.GetNumber(): p.GetNetname() for p in f.Pads()}
track('GND', 'B.Cu', [(85.625, 34.2), 'C209.2'], .2); track('GND', 'B.Cu', ['C209.2', (at('C218.2')[0], at('C209.2')[1]), 'C218.2'], .15, .5)
X = at('C208.2')[0]; track('GND', 'B.Cu', ['C229.2', (X, 36.6), 'C217.2'], .15, .5); track('GND', 'B.Cu', ['C217.2', 'C230.2'], .15)
# the row of the 10 uF: 0.32 mm up, C221, C222, C223 in line with their balls; straight lines, no slanted ones
cut('GND', 87.2, 39.7, 87.5, 41.7, 'B.Cu'); cut('GND', 88.8, 43.2, 92.6, 43.4, 'B.Cu'); cut('+3V3', 85.9, 39.7, 92.5, 43.5, 'B.Cu'); cut('+3V3', 92.1, 39.3, 94.3, 41.7, 'B.Cu')
for r, x in dict(C221=85.775, C222=87.225, C223=88.825, C219=90.8, C220=92.45).items(): place(r, x, 42.175)
track('GND', 'B.Cu', ['C224.2', 'C222.2', 'C221.2'], .2); track('GND', 'B.Cu', ['C231.2', (at('C231.2')[0], at('C221.2')[1]), 'C221.2'], .2, [.5])
cut('GND', 92.4, 43.2, 92.9, 43.9, 'B.Cu'); track('GND', 'B.Cu', ['C223.2', 'C219.2', 'C220.2'], .1); track('GND', 'B.Cu', ['C220.2', (92.45, 43.8), (92.825, 43.8)], .2, [.3])
novia('I2C_SCL', (85.25, 42.9)); cut('I2C_SCL', 83.8, 41.4, 85.3, 43.0, 'B.Cu'); cut('I2C_SCL', 85.2, 42.8, 86.3, 44.5, 'In6.Cu'); micro('I2C_SCL', (84.95, 42.6)); track('I2C_SCL', 'B.Cu', [(83.846, 41.496), (84.95, 42.6)], .1); track('I2C_SCL', 'In6.Cu', [(84.95, 42.6), (84.95, 43.12), (86.25, 44.42)], .1, [.3])
track('+3V3', 'B.Cu', ['C224.1', (88.025, at('C222.1')[1]), 'C222.1'], .2, [.4]); track('+3V3', 'B.Cu', ['C222.1', 'C221.1'], .2)
track('+3V3', 'B.Cu', ['C230.1', 'C223.1'], .2); track('+3V3', 'B.Cu', ['C223.1', 'C219.1'], .2); track('+3V3', 'B.Cu', ['C219.1', 'C220.1'], .2)
x, y = at('C220.1'); track('+3V3', 'B.Cu', ['C220.1', (94.225, y - (94.225 - x)), (94.225, 37.2)], .1, [.5])
track('+2V5', 'B.Cu', ['C218.1', 'C216.1'], .16); # +2V5: C213, C214, FB201 and C210 stand at the place where the line from U103 arrives, an area on In3 leads to the balls: no more hops between B and In6
track('+2V5', 'B.Cu', ['C215.1', 'C217.1'], .16)
for t in [t for t in b.GetTracks() if short(t.GetNetname()) == '+2V5' and P(t.GetPosition())[0] > 80 and (t.Type() == VT and t.GetViaType() == pcbnew.VIATYPE_MICROVIA or t.Type() != VT and (L(t.GetLayer()) == 'In6.Cu' or L(t.GetLayer()) == 'B.Cu' and not near(P(t.GetStart()), at('C218.1'), .02) and not near(P(t.GetStart()), at('C215.1'), .02) and not near(P(t.GetStart()), at('C216.1'), .02)))]: off(t)
cut(PLL, 87.1, 27.0, 98.0, 31.7, 'B.Cu')
place('C213', 80.375, 27.825); place('C214', 78.75, 27.825); place('FB201', 82.0, 27.8625); place('C210', 81.0875, 25.14, 180)
novia('GND', (94.4, 30.25), (96.15, 30.125), (92.0, 25.137)); cut('GND', 94.3, 30.1, 96.3, 31.7, 'B.Cu')
[fvia('GND', at(r)) for r in ('C213.2', 'C214.2', 'C210.2')]
track('+2V5', 'B.Cu', ['C214.1', 'C213.1'], .3); track('+2V5', 'B.Cu', ['C213.1', 'FB201.1'], .3)
z0 = next(z for z in b.Zones() if z.GetZoneName() == '+1V1 finger'); z = z0.Duplicate(False).Cast(); z.SetZoneName('+2V5 to the balls'); z.SetNet(netof('+2V5')); z.SetAssignedPriority(z0.GetAssignedPriority() + 1); b.Add(z)
s = pcbnew.SHAPE_POLY_SET(); s.NewOutline(); [s.Append(V(q)) for q in ((79.9, 28.15), (85.0, 28.15), (85.0, 36.85), (83.3, 36.85), (83.3, 29.7), (79.9, 29.7))]; z.Outline().RemoveAllContours(); z.Outline().Append(s)
track('+2V5', 'In3.Cu', [(84.825, 36.6), (85.225, 37.0), (87.625, 37.0), (88.025, 37.4)], .1, .3)
# PLL supply: bead, C210, then the old way
novia(PLL, (87.175, 27.95)); cut(PLL, 85.3, 27.9, 87.2, 30.1, 'In6.Cu'); micro(PLL, (87.3, 27.95))
track(PLL, 'B.Cu', ['FB201.2', 'C210.1', (87.3, 25.14), (87.3, 27.95)], .16, [0, .5]); track(PLL, 'In6.Cu', [(87.3, 27.95), (85.425, 29.825), (85.425, 30.05)], .16)
# +1V1: the three 10 uF stand in a row on the vias of the +1V1 finger (In3), the area on B is only as large as the balls need
for r in ('C201', 'C202', 'C203'): q = at(r + '.2'); [off(t) for t in list(b.GetTracks()) if short(t.GetNetname()) == 'GND' and math.dist(P(t.GetPosition()), q) < .4 and (t.Type() == VT or L(t.GetLayer()) == 'B.Cu')]
novia('+1V1', (87.2, 32.35), (87.2, 31.69), (91.15, 32.2), (82.9, 34.2)); cut('+1V1', 87.1, 31.6, 91.2, 32.4, 'B.Cu'); cut('+1V1', 82.3, 32.2, 83.0, 34.3, 'B.Cu'); cut('+1V1', 82.8, 31.2, 91.3, 35.85, 'In6.Cu')
for r, x in dict(C202=88.25, C203=89.85, C201=91.45).items(): place(r, x, 25.525, -90 if at(r + '.1')[1] < at(r + '.2')[1] else None); print(r, at(r + '.1'), at(r + '.2')); fvia('GND', at(r + '.2'))
track('+1V1', 'B.Cu', ['C202.1', 'C203.1'], .5); track('+1V1', 'B.Cu', ['C203.1', 'C201.1'], .5)
area('+1V1', 'B.Cu', (86.4, 35.5), box(85.2, 35.2, 89.3, 39.35))
track(PLL, 'B.Cu', [(86.827, 35.0), (87.225, 35.0), 'C212.1'], .16, [.4])
done(sys.argv[2])
