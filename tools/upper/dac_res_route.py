#!/usr/bin/env python3
"""dac_res_route.py board.kicad_pcb : DAC data buses through the series arrays RN201..RN208.
Groups: under the FPGA - bus B on the front (RN203/RN204) and bus A on the back (RN205/RN206, through vias);
outer lanes - bus B west (RN201/RN202, front) and bus A east (RN207/RN208, back): bus side only here."""
import sys, math, pcbnew
sys.path.insert(0, '/home/dima54/Projects/mira/tools/upper')
from pairlib import round_path, emit
MM = pcbnew.FromMM; mm = pcbnew.ToMM; V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
fn = sys.argv[1]; b = pcbnew.LoadBoard(fn)
F, I1, I6, B = pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In6_Cu, pcbnew.B_Cu
W = 0.1; R = 0.15
FP = '/FPGA, configuration, range registers/DAC_%s_F'; BUS = '/Channels/DAC_%s'
u = b.FindFootprintByReference('U201')
ball = {p.GetNumber(): (mm(p.GetPosition().x), mm(p.GetPosition().y)) for p in u.Pads()}
ballnet = {p.GetNumber(): p.GetNetname() for p in u.Pads()}
def pad_of(net):
    """array pad carrying this net -> (x, y)"""
    for r in range(201, 209):
        for p in b.FindFootprintByReference('RN%d' % r).Pads():
            if p.GetNetname() == net: return (mm(p.GetPosition().x), mm(p.GetPosition().y))
    raise KeyError(net)
def ball_of(net):
    return [k for k, v in ballnet.items() if v == net][0]
def track(path, layer, net):
    emit(b, round_path([(p[0], p[1], R) for p in path]), layer, b.FindNet(net), W)
def via(x, y, net, micro_layers=None):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetNet(b.FindNet(net))
    if micro_layers:
        v.SetViaType(pcbnew.VIATYPE_MICROVIA); v.SetLayerPair(*micro_layers); v.SetWidth(pcbnew.F_Cu, MM(0.25)); v.SetDrill(MM(0.1))
    else:
        v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(F, B); v.SetWidth(pcbnew.F_Cu, MM(0.5)); v.SetDrill(MM(0.3))
    b.Add(v)
def lane_top(net, layer, y_new, x_hint=None):
    """move the open top end (y 44.6) of a lane to y_new; returns lane x"""
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T or t.GetLayer() != layer or t.GetNetname() != net: continue
        for end in ('Start', 'End'):
            q = getattr(t, 'Get' + end)()
            if abs(mm(q.y) - 44.6) < 0.01 and (x_hint is None or abs(mm(q.x) - x_hint) < 0.01):
                getattr(t, 'Set' + end)(V(mm(q.x), y_new)); return mm(q.x)
    raise KeyError(net)
def lane_by_x(layer, x, y_new):
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T or t.GetLayer() != layer: continue
        for end in ('Start', 'End'):
            q = getattr(t, 'Get' + end)()
            if abs(mm(q.y) - 44.6) < 0.01 and abs(mm(q.x) - x) < 0.01:
                getattr(t, 'Set' + end)(V(mm(q.x), y_new)); return t.GetNetname()
    raise KeyError(x)

# ---- lanes of other nets that end where the new vias go: tops lowered (they are open stubs)
for layer, x, y in ((I1, 88.61, 46.9), (I1, 90.16, 46.9), (I6, 85.05, 47.7), (I6, 83.5, 44.95), (I1, 82.95, 45.45), (I1, 85.26, 45.45), (I1, 85.56, 45.45)):
    print('stub lowered:', lane_by_x(layer, x, y).split('/')[-1], 'to y', y)

# ---- FPGA side, groups under the FPGA
def fpga_to_pad_front(line):
    """ball -> front-side array pad, straight south on F (row B balls through the slot between row A balls)"""
    net = FP % line; k = ball_of(net); bx, by = ball[k]; px, py = pad_of(net)
    if k[0] == 'A': path = [(bx, by), (bx, 44.75), (px, 44.75 + abs(px - bx)), (px, py)]
    else:
        sx = bx + (0.4 if px > bx else -0.4)
        path = [(bx, by), (sx, by + 0.4), (sx, 44.75), (px, 44.75 + abs(px - sx)), (px, py)]
    track(path, F, net)
for line in ('B6', 'B5', 'B4', 'B0', 'B1', 'B2', 'B3'): fpga_to_pad_front(line)
Y1, Y2 = 44.45, 44.95       # through-via rows south of the ball field; row 2 only east of the chain line end (x 83.4)
def fpga_to_pad_back(line):
    net = FP % line; k = ball_of(net); bx, by = ball[k]; px, py = pad_of(net)
    if k[0] == 'A':
        vx, vy = bx, Y1; track([(bx, by), (vx, vy)], F, net)
    else:
        vx, vy = bx + 0.4, Y2; track([(bx, by), (vx, by + 0.4), (vx, vy)], F, net)
    via(vx, vy, net); dx = abs(px - vx)
    if dx < 0.01: track([(vx, vy), (px, py)], B, net)
    else:
        ys = max(vy, 45.4 - dx); track([(vx, vy), (vx, ys), (px, ys + dx), (px, py)] if ys > vy + 0.01 else [(vx, vy), (px, vy + dx), (px, py)], B, net)
for line in ('A3', 'A2', 'A1', 'A0', 'A6', 'A5', 'A4'): fpga_to_pad_back(line)

# ---- bus side, groups under the FPGA: microvia in the pad (two staggered rows), jog to the lane
YV = (46.025, 46.275)
def bus_in_pad(lines, inner, micro, ys):
    for i, line in enumerate(lines):
        net = BUS % line; px, py = pad_of(net); yv = YV[i % 2]
        via(px, yv, net, micro)
        y0 = ys[i]; xl = lane_top(net, inner, y0 + 0.02)      # placeholder, set properly below
        y1 = y0 + abs(xl - px)
        lane_top_fix(net, inner, xl, y1)
        track([(px, yv), (px, y0), (xl, y1)] if abs(xl - px) > 1e-6 else [(px, yv), (px, y1)], inner, net)
def lane_top_fix(net, layer, x, y):
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T or t.GetLayer() != layer or t.GetNetname() != net: continue
        for end in ('Start', 'End'):
            q = getattr(t, 'Get' + end)()
            if abs(mm(q.x) - x) < 0.01 and mm(q.y) < 47.5:
                other = t.GetEnd() if end == 'Start' else t.GetStart()
                if mm(other.y) > mm(q.y): getattr(t, 'Set' + end)(V(x, y)); return
    raise KeyError(net)
bus_in_pad(['B6', 'B5', 'B4'], I1, (F, I1), [46.5, 46.5, 46.5])
bus_in_pad(['B0', 'B1', 'B2', 'B3'], I1, (F, I1), [46.5, 46.65, 46.65, 46.5])
bus_in_pad(['A3', 'A2', 'A1', 'A0'], I6, (B, I6), [46.5, 46.65, 46.8, 46.8])
bus_in_pad(['A6', 'A5', 'A4'], I6, (B, I6), [46.5, 46.65, 46.8])

# ---- bus side, outer groups: pad -> short fan on the outer layer -> microvia on the lane (rows 44.43 / 44.73)
YA, YB = 44.43, 44.73
def bus_fan(lines, rows, outer, inner, micro):
    for line, yv in zip(lines, rows):
        net = BUS % line; px, py = pad_of(net); xl = lane_top(net, inner, yv)
        via(xl, yv, net, micro)
        dx = xl - px
        path = [(px, py), (px, yv - abs(dx)), (xl, yv)] if abs(dx) > 0.2 else [(px, py), (xl, py + abs(dx)), (xl, yv)]
        track(path, outer, net)
bus_fan(['B13', 'B12', 'B11'], [YA, YB, YA], F, I1, (F, I1))
bus_fan(['B10', 'B9', 'B8', 'B7'], [YA, YB, YA, YB], F, I1, (F, I1))
bus_fan(['A13', 'A12', 'A11', 'A10'], [YB, YA, YB, YA], B, I6, (B, I6))
bus_fan(['A9', 'A8', 'A7'], [YA, YB, YA], B, I6, (B, I6))
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(fn)
