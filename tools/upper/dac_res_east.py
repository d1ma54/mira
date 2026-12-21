#!/usr/bin/env python3
"""dac_res_east.py board.kicad_pcb : FPGA -> RN207 / RN208 (DAC bus A, east lanes, arrays on the back side), 7 lines.
DAC_A11..A13: ball -> In1 north of the corner GND via -> three through vias in a row inside the FPGA courtyard (y 43.89)
-> back layer -> comb to RN207 from the north-west.
DAC_A7..A10: three lines leave on In1 south of ball row A, pass under that via row, rise east of the FPGA and go up to the
front layer; DAC_A10 is on the front layer from its ball. Four through vias east of RN208 -> back layer -> comb from the
north-east. Hole clearance 0.2 sets the pitch: 0.575 between vias, 0.40 from a via centre to a passing track."""
import sys, pcbnew
sys.path.insert(0, '/home/dima54/Projects/mira/tools/upper')
from pairlib import round_path, emit
MM = pcbnew.FromMM; mm = pcbnew.ToMM; V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
fn = sys.argv[1]; b = pcbnew.LoadBoard(fn)
F, B, I1 = pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu
ALL = list(b.GetTracks())
FP = '/FPGA, configuration, range registers/DAC_A%d_F'
BALL = {'A7': 9, 'B8': 8, 'A8': 7, 'B2': 10, 'A4': 13, 'B5': 11, 'B7': 12}        # after sch_dac_east_balls.py
nets = {FP % n for n in BALL.values()}
for t in ALL:
    if t.GetNetname() in nets: b.Remove(t)                                         # old stubs
u = b.FindFootprintByReference('U201'); pads = {p.GetNumber(): p for p in u.Pads()}
for k, n in BALL.items(): pads[k].SetNet(b.FindNet(FP % n))
ball = {k: (mm(pads[k].GetPosition().x), mm(pads[k].GetPosition().y)) for k in BALL}
def pad_of(n):
    for r in (207, 208):
        for p in b.FindFootprintByReference('RN%d' % r).Pads():
            if p.GetNetname() == FP % n: return (mm(p.GetPosition().x), mm(p.GetPosition().y))
def track(path, layer, n, r=0.15):
    emit(b, round_path([(p[0], p[1], r) for p in path]), layer, b.FindNet(FP % n), 0.1)
def micro(k):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(*ball[k])); v.SetNet(pads[k].GetNet()); v.SetViaType(pcbnew.VIATYPE_MICROVIA)
    v.SetLayerPair(F, I1); v.SetWidth(F, MM(0.25)); v.SetDrill(MM(0.1)); b.Add(v)
def via(x, y, n):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetNet(b.FindNet(FP % n)); v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(F, B); v.SetWidth(F, MM(0.45)); v.SetDrill(MM(0.3)); b.Add(v)
def micro_at(x, y, n):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetNet(b.FindNet(FP % n)); v.SetViaType(pcbnew.VIATYPE_MICROVIA)
    v.SetLayerPair(F, I1); v.SetWidth(F, MM(0.25)); v.SetDrill(MM(0.1)); b.Add(v)
# open In1 lane end at x 93.04 (scope reference, not connected yet) lowered: three lines pass above it
for t in ALL:
    if t.Type() != pcbnew.PCB_VIA_T and t.GetLayer() == I1 and abs(mm(t.GetStart().x) - 93.04) < 0.02 and abs(mm(t.GetEnd().x) - 93.04) < 0.02:
        if abs(mm(t.GetStart().y) - 44.6) < 0.01: t.SetStart(V(mm(t.GetStart().x), 45.3))
        if abs(mm(t.GetEnd().y) - 44.6) < 0.01: t.SetEnd(V(mm(t.GetEnd().x), 45.3))
YV = 43.89
V1, V2, V3 = (93.44, YV), (94.015, YV), (94.59, YV)
EV = [(103.3, YV), (104.1, YV), (104.9, YV), (105.7, YV)]            # DAC_A7, A8, A9, A10
for k in ('A8', 'A7', 'A4', 'B8', 'B7', 'B5'): micro(k)
# ---- west group: In1 to the via row
x, y = ball['A4']; track([(x, y), (x + 0.42, 43.38), (93.00, 43.38), (93.42, 43.80), V1], I1, 13, 0.1)
x, y = ball['B5']; track([(x, y), (x + 0.18, 43.18), (V2[0] - (YV - 43.18), 43.18), V2], I1, 11)
x, y = ball['B7']; track([(x, y), (x + 0.3, 42.70), (93.13, 42.70), (93.85, 43.42), (V3[0] - (YV - 43.42), 43.42), V3], I1, 12)
for p, n in ((V1, 13), (V2, 11), (V3, 12)): via(p[0], p[1], n)
# ---- east group: In1 south of row A, under the via row, up east of the FPGA, microvia to the front layer
YS = [44.30, 44.61, 44.92]; YF = [42.50, 42.875, 43.25]               # DAC_A9, A8, A7: In1 rows, front rows
x, y = ball['A7']; p9 = [(x, y), (x + 0.41, 44.21), (93.01, 44.21), (93.11, YS[0])]
x, y = ball['B8']; p8 = [(x, y), (x + 0.4, 43.40), (x + 0.4, 44.21), (x + 0.6, 44.41), (92.90, 44.41), (93.09, YS[1])]
x, y = ball['A8']; p7 = [(x, y), (x, 44.41), (x + 0.2, 44.61), (92.50, 44.61), (92.79, YS[2])]
for j, (n, p) in enumerate(((9, p9), (8, p8), (7, p7))):
    xs = 95.30 + 0.35 * j; xm = xs + YS[j] - YF[j]; xe, ye = EV[2 - j]
    track(p + [(xs, YS[j]), (xm, YF[j])], I1, n, 0.1); micro_at(xm, YF[j], n)
    track([(xm, YF[j]), (xe, YF[j]), (xe, ye)], F, n); via(xe, ye, n)
x, y = ball['B2']; xe, ye = EV[3]
track([(x, y), (x + 0.39, 43.39), (95.40, 43.39), (96.69, 42.10), (xe - 0.4, 42.10), (xe - 0.4, 43.05), (xe, 43.45), (xe, ye)], F, 10); via(xe, ye, 10)
# ---- back layer
YO = [43.42, YV, 44.31]; YR = [42.70, 43.00, 43.30]                  # DAC_A11, A12, A13
head = {11: [V2, (94.015, 43.60), (94.195, 43.42)], 12: [V3], 13: [V1, (93.44, 44.20), (93.55, 44.31)]}
for i, n in enumerate((11, 12, 13)):
    px, py = pad_of(n); d = YO[i] - YR[i]
    tail = [(px - 0.3, YR[i]), (px - 0.12, py), (px, py)] if n == 13 else [(px, YR[i]), (px, py)]
    xs = 96.6 + 0.15 * i
    track(head[n] + [(xs, YO[i]), (xs + d, YR[i])] + tail, B, n, 0.1)
for j, n in enumerate((7, 8, 9, 10)):
    px, py = pad_of(n); xe, ye = EV[j]; yr = 43.05 - 0.3 * j
    track([(xe, ye), (xe, yr), (px, yr), (px, py)], B, n)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn)
