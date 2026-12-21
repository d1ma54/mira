#!/usr/bin/env python3
"""dac_res_west.py board.kicad_pcb : FPGA -> RN201/RN202 (DAC bus B, west lanes), 7 lines.
Six lines leave the south rows on In1 under the south-west corner of the FPGA (rows y 42.4..43.4), fan out to a
column of microvias (x 77.4, pitch 0.45) and go on the front layer to the arrays; DAC_B7 stays on the front layer."""
import sys, pcbnew
sys.path.insert(0, '/home/dima54/Projects/mira/tools/upper')
from pairlib import round_path, emit
MM = pcbnew.FromMM; mm = pcbnew.ToMM; V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
fn = sys.argv[1]; b = pcbnew.LoadBoard(fn)
F, I1 = pcbnew.F_Cu, pcbnew.In1_Cu
W = 0.1; FP = '/FPGA, configuration, range registers/DAC_%s_F'
u = b.FindFootprintByReference('U201'); pads = {p.GetNumber(): p for p in u.Pads()}
# ball swap made in the schematic after 0.16.17: B14 <-> B10
want = {'B14': FP % 'B12', 'B10': FP % 'B10'}
for k, n in want.items(): pads[k].SetNet(b.FindNet(n))
ball = {k: (mm(p.GetPosition().x), mm(p.GetPosition().y)) for k, p in pads.items()}
def pad_of(net):
    for r in (201, 202):
        for p in b.FindFootprintByReference('RN%d' % r).Pads():
            if p.GetNetname() == net: return (mm(p.GetPosition().x), mm(p.GetPosition().y))
def track(path, layer, net, r=0.2):
    emit(b, round_path([(p[0], p[1], r) for p in path]), layer, b.FindNet(net), W)
def micro(x, y, net):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetNet(b.FindNet(net)); v.SetViaType(pcbnew.VIATYPE_MICROVIA)
    v.SetLayerPair(F, I1); v.SetWidth(F, MM(0.25)); v.SetDrill(MM(0.1)); b.Add(v)
XF, XV = 79.2, 77.4
YE = [42.4, 42.6, 42.8, 43.0, 43.2, 43.4]           # In1 rows at the FPGA edge
YV = [42.15, 42.6, 43.05, 43.5, 43.95, 44.4]         # microvia column
YR = [41.3, 41.6, 41.9, 42.2, 42.5, 42.8]            # front-layer rows to the arrays
# line: (ball, In1 points under the FPGA up to its edge row)
LINES = [('B13', 'B9',  [(86.025, 42.6), (82.15, 42.6), (81.95, 42.4)]),
         ('B12', 'B14', [(82.2, 43.0), (81.8, 42.6)]),
         ('B11', 'B13', [(82.925, 43.3), (82.2, 43.3), (81.7, 42.8)]),
         ('B10', 'B10', [(84.4, 43.0), (83.9, 43.5), (82.1, 43.5), (81.6, 43.0)]),
         ('B9',  'A9',  [(86.025, 43.4), (85.2, 43.4), (84.9, 43.7), (82.0, 43.7), (81.5, 43.2)]),
         ('B8',  'A10', [(85.525, 43.9), (81.9, 43.9), (81.4, 43.4)])]
for k, (line, bk, pts) in enumerate(LINES):
    net = FP % line; assert pads[bk].GetNetname() == net, (bk, pads[bk].GetNetname())
    bx, by = ball[bk]; micro(bx, by, net)
    d = YV[k] - YE[k]
    xs = 79.5 if d <= 0 else 79.11 + 0.23 * (k - 2)   # the fan is finished inside the FPGA courtyard (x > 78.78, 0.1 mm rule); southern lines start in steps
    path = [(bx, by)] + pts + [(xs, YE[k])] + ([(xs - abs(d), YV[k])] if abs(d) > 1e-6 else []) + [(XV, YV[k])]
    track(path, I1, net); micro(XV, YV[k], net)
    px, py = pad_of(net); s = YV[k] - YR[k]
    track([(XV, YV[k]), (XV - 0.2, YV[k]), (XV - 0.2 - s, YR[k]), (px, YR[k]), (px, py)], F, net, 0.3)
# DAC_B7: front layer all the way, below the microvia column
net = FP % 'B7'
for t in list(b.GetTracks()):
    if t.GetNetname() == net and t.Type() != pcbnew.PCB_VIA_T: b.Remove(t)
bx, by = ball['B16']; px, py = pad_of(net)
track([(bx, by), (79.9, 43.0), (78.1, 44.8), (77.0, 44.8), (75.3, 43.1), (px, 43.1), (px, py)], F, net, 0.3)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(fn)
