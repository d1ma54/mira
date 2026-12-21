#!/usr/bin/env python3
"""dac_east_spread.py board.kicad_pcb : DAC_A7..A10 (FPGA -> through vias east of RN208) moved off the LVDS pair SB_D0.
Before (dac_res_east.py) the front-layer rows y 42.50 / 42.875 lay right above the pair on In1 (y 42.62-43.01, 3.6 mm along).
Now: A10 and A9 run between the pairs SB_D1 and SB_D0 (y 41.75 / 42.13), A8 south of the pair (y 43.26),
A7 south of the DAC_CLK12 lane via (y 44.68) and enters its via from below. Pairs are only crossed at 90 or 45 degrees.
Through vias, back-layer tracks and ball escapes on In1 keep their geometry."""
import sys, pcbnew
sys.path.insert(0, '/home/dima54/Projects/mira/tools/upper')
from pairlib import round_path, emit
MM = pcbnew.FromMM; mm = pcbnew.ToMM; V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
fn = sys.argv[1]; b = pcbnew.LoadBoard(fn)
F, B, I1 = pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu
FP = '/FPGA, configuration, range registers/DAC_A%d_F'
BALL = {'A7': 9, 'B8': 8, 'A8': 7, 'B2': 10}
nets = {FP % n for n in BALL.values()}
gone = []
for t in list(b.GetTracks()):
    if t.GetNetname() not in nets: continue
    if t.Type() == pcbnew.PCB_VIA_T:
        if t.GetViaType() == pcbnew.VIATYPE_MICROVIA: gone.append(t); b.Remove(t)
    elif t.GetLayer() in (F, I1): gone.append(t); b.Remove(t)
u = b.FindFootprintByReference('U201'); pads = {p.GetNumber(): p for p in u.Pads()}
ball = {k: (mm(pads[k].GetPosition().x), mm(pads[k].GetPosition().y)) for k in BALL}
def track(path, layer, n, r=0.15):
    emit(b, round_path([(p[0], p[1], r) for p in path]), layer, b.FindNet(FP % n), 0.1)
def micro_at(x, y, n):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetNet(b.FindNet(FP % n)); v.SetViaType(pcbnew.VIATYPE_MICROVIA)
    v.SetLayerPair(F, I1); v.SetWidth(F, MM(0.25)); v.SetDrill(MM(0.1)); b.Add(v)
YV = 43.89
EV = [(103.3, YV), (104.1, YV), (104.9, YV), (105.7, YV)]            # DAC_A7, A8, A9, A10 (vias stay)
for k in ('A8', 'A7', 'B8'): micro_at(ball[k][0], ball[k][1], BALL[k])
YS = [44.30, 44.61, 44.92]; YF = [42.13, 43.26, 44.68]               # DAC_A9, A8, A7: In1 rows, front rows
x, y = ball['A7']; p9 = [(x, y), (x + 0.41, 44.21), (93.01, 44.21), (93.11, YS[0])]
x, y = ball['B8']; p8 = [(x, y), (x + 0.4, 43.40), (x + 0.4, 44.21), (x + 0.6, 44.41), (92.90, 44.41), (93.09, YS[1])]
x, y = ball['A8']; p7 = [(x, y), (x, 44.41), (x + 0.2, 44.61), (92.50, 44.61), (92.79, YS[2])]
for j, (n, p) in enumerate(((9, p9), (8, p8), (7, p7))):
    xs = 95.30 + 0.35 * j; xm = xs + YS[j] - YF[j]; xe, ye = EV[2 - j]
    track(p + [(xs, YS[j]), (xm, YF[j])], I1, n, 0.1); micro_at(xm, YF[j], n)
    track([(xm, YF[j]), (xe, YF[j]), (xe, ye)], F, n)
x, y = ball['B2']; xe, ye = EV[3]; YA = 41.75
track([(x, y), (x + 0.39, 43.39), (95.40, 43.39), (95.40 + 43.39 - YA, YA), (xe - 0.4, YA), (xe - 0.4, 43.05), (xe, 43.45), (xe, ye)], F, 10)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn)
