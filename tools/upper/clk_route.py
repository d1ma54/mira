#!/usr/bin/env python3
"""clk_route.py board.kicad_pcb netlist.xml : the 16 DAC clocks, FPGA -> series arrays -> channel lanes (step 6.3).
ball -> front layer -> through via at the FPGA edge (two columns inside the courtyard) -> back layer -> array RN209..RN212
(back side) -> microvia -> In6 trunk above the chain band -> lane. Front-channel lanes (In1) are reached by one more
through via at the lane top. CH11 and CH4 lie under the FPGA and come to the southmost row from the other side."""
import sys, re, pcbnew, xml.etree.ElementTree as ET
sys.path.insert(0, '/home/dima54/Projects/mira/tools/upper')
from pairlib import round_path, emit
MM = pcbnew.FromMM; mm = pcbnew.ToMM; V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
fn, nl = sys.argv[1], sys.argv[2]; b = pcbnew.LoadBoard(fn)
F, B, I1, I6 = pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu, pcbnew.In6_Cu
ALL = list(b.GetTracks())
P = '/FPGA, configuration, range registers/'; CH = '/Channels/'
esc = lambda n: re.sub(r'\(([^)]*)\)', lambda m: '(' + m.group(1).replace('/', '{slash}') + ')', n)
# ---- 1. old stubs
ser = [n.GetNetname() for n in b.GetNetInfo().NetsByName().values() if n.GetNetname().endswith('/SRL_SER')][0]
rst = [n.GetNetname() for n in b.GetNetInfo().NetsByName().values() if n.GetNetname().endswith('/PA_RESET')][0]
keep = {P + 'DAC_CLK1_F': ser, P + 'DAC_CLK9_F': rst}; retag = []; removed = 0
def inbox(t, x0, x1, y0, y1):
    pts = [t.GetPosition()] if t.Type() == pcbnew.PCB_VIA_T else [t.GetStart(), t.GetEnd()]
    return all(x0 < mm(p.x) < x1 and y0 < mm(p.y) < y1 for p in pts)
for t in ALL:
    n = t.GetNetname()
    if n in keep: retag.append((t, keep[n]))
    elif re.fullmatch(re.escape(P) + r'DAC_CLK\d+_F', n): b.Remove(t); removed += 1
    elif n in (ser, rst) and inbox(t, 79.7, 81.8, 38.8, 39.6): b.Remove(t); removed += 1
    elif n == 'GND' and t.Type() != pcbnew.PCB_VIA_T and t.GetLayer() == F and inbox(t, 92.3, 93.9, 41.7, 41.9): b.Remove(t); removed += 1
print('old stubs removed', removed, 'kept for SRL_SER / PA_RESET', len(retag))
# ---- 2. nets from the netlist
want = {}
for net in ET.parse(nl).getroot().iter('net'):
    for n in net.findall('node'):
        if n.get('ref') in ('U201', 'RN209', 'RN210', 'RN211', 'RN212'): want[(n.get('ref'), n.get('pin'))] = esc(net.get('name'))
for name in set(want.values()):
    if b.FindNet(name) is None: b.Add(pcbnew.NETINFO_ITEM(b, name))
ch = 0
for ref in ('U201', 'RN209', 'RN210', 'RN211', 'RN212'):
    for p in b.FindFootprintByReference(ref).Pads():
        w = want.get((ref, p.GetNumber()))
        if w and p.GetNetname() != w: p.SetNet(b.FindNet(w)); ch += 1
for t, n in retag: t.SetNet(b.FindNet(n))
print('pad nets changed', ch)
# ---- helpers
def seg(pts, layer, net, w=0.1):
    for a, c in zip(pts, pts[1:]):
        if abs(a[0] - c[0]) < 1e-6 and abs(a[1] - c[1]) < 1e-6: continue
        s = pcbnew.PCB_TRACK(b); s.SetStart(V(*a)); s.SetEnd(V(*c)); s.SetLayer(layer); s.SetWidth(MM(w)); s.SetNet(b.FindNet(net)); b.Add(s)
def arcs(pts, layer, net, r=0.15):
    emit(b, round_path([(p[0], p[1], r) for p in pts]), layer, b.FindNet(net), 0.1)
def micro(x, y, net, outer, inner):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetNet(b.FindNet(net)); v.SetViaType(pcbnew.VIATYPE_MICROVIA)
    v.SetLayerPair(outer, inner); v.SetWidth(outer, MM(0.25)); v.SetDrill(MM(0.1)); b.Add(v)
def thru(x, y, net, d=0.45):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetNet(b.FindNet(net)); v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(F, B); v.SetWidth(F, MM(d)); v.SetDrill(MM(0.3)); b.Add(v)
u = b.FindFootprintByReference('U201'); ball = {p.GetNumber(): (mm(p.GetPosition().x), mm(p.GetPosition().y), p.GetNetname()) for p in u.Pads()}
def place(ref, x, y, rot):
    f = b.FindFootprintByReference(ref)
    if not f.IsFlipped(): f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetOrientationDegrees(rot); f.SetPosition(V(x, y))
    return {p.GetNumber(): (mm(p.GetPosition().x), mm(p.GetPosition().y), p.GetNetname()) for p in f.Pads()}
# R205 (back side, config pull-up) stands where the east via columns go: 1.57 mm north
r205 = b.FindFootprintByReference('R205'); r205.SetPosition(V(mm(r205.GetPosition().x), 38.6))
# six config resistors on the front side next to the east via columns: the near column 0.22 mm east, the far one 0.13
for ref, dx in (('R206', 0.22), ('R208', 0.22), ('R209', 0.22), ('R207', 0.13), ('R210', 0.13), ('R220', 0.13)):
    f_ = b.FindFootprintByReference(ref); f_.SetPosition(V(mm(f_.GetPosition().x) + dx, mm(f_.GetPosition().y)))
# open In1 lane end at x 81.2 (scope driver, not routed yet) lowered so that the CH11 clock passes above it
for t in ALL:
    if t.Type() != pcbnew.PCB_VIA_T and t.GetLayer() == I1 and abs(mm(t.GetStart().x) - 81.2) < 0.01 and abs(mm(t.GetEnd().x) - 81.2) < 0.01:
        if abs(mm(t.GetStart().y) - 44.6) < 0.01: t.SetStart(V(81.2, 45.3))
        if abs(mm(t.GetEnd().y) - 44.6) < 0.01: t.SetEnd(V(81.2, 45.3))
# ---- 3. one flank
def flank(s, xe, rows, arrN, arrS, lanes, special):
    """s = -1 west / +1 east (direction from the FPGA to the channels); xe = x of the ball column at the edge;
    rows: 8 balls north -> south; lanes: 7 (clock, x, front?) in row order; special = (clock, kind, x) for row 8"""
    x1, x2 = xe + s * 1.475, xe + s * 2.075            # via columns: inner, outer
    xa = xe + s * 2.925                                 # arrays
    pads = {}
    for ref, yc in ((arrN, rows[0][1] + 0.6), (arrS, rows[4][1] + 0.6)):
        pads.update({(ref, k): v for k, v in place(ref, xa, yc, 180 if s < 0 else 0).items()})
    for r, (bn, yv) in enumerate(rows, 1):
        bx, by, net = ball[bn]; net = b.FindFootprintByReference('U201').FindPadByNumber(bn).GetNetname()
        xv = x2 if r % 2 else x1
        # ball -> through via, front layer
        if abs(bx - xe) < 0.01: pts = [(bx, by)]; yt = by
        else: pts = [(bx, by), (bx + s * 0.254, by + 0.254), (bx + s * 0.607, by + 0.4)]; yt = by + 0.4
        d = yv - yt; xk = xe + s * 0.875 if abs(d) < 0.15 else xe + s * 0.725
        pts += [(xk, yt), (xk + s * abs(d), yv), (xv, yv)]
        seg(pts, F, net); thru(xv, yv, net)
        # through via -> array, back layer
        fp = [v for v in pads.values() if v[2] == net]; assert len(fp) == 1, (bn, net)
        assert abs(fp[0][1] - yv) < 0.01, (bn, fp[0][1], yv)
        seg([(xv, yv), (fp[0][0], yv)], B, net)
        clk = CH + net.split('/')[-1][:-2]
        bp = [v for v in pads.values() if v[2] == clk]; assert len(bp) == 1, clk
        px = bp[0][0]; xm = px if r % 2 == 0 else px + s * 0.3
        if xm != px: seg([(px, yv), (xm, yv)], B, clk)
        micro(xm, yv, clk, B, I6)
        if r < 8:
            c, xl, front = lanes[r - 1]; assert CH + 'DAC_CLK%d' % c == clk, (r, clk, c)
            ytr = 41.0 + 0.38 * (r - 1); dd = ytr - yv; xk = xa + s * (1.7 - 0.15 * (r - 1))
            path = [(xm, yv), (xk, yv), (xk + s * dd, ytr), (xl, ytr)]
            if front:                 # the lane end is added by clk_lane_vias.py, which looks for a free via site
                arcs(path[:3] + [(xk + s * (dd + 0.3), ytr)], I6, clk)
            else: arcs(path + [(xl, 44.6)], I6, clk)
        else:
            c, kind, xl = special; assert CH + 'DAC_CLK%d' % c == clk, (clk, c)
            if kind == 'front':      # lane on In1 under the FPGA: through via inside the courtyard corner
                xt = xe + s * 1.225
                arcs([(xm, yv), (xa, yv), (xa, 44.7), (xt, 44.7)], I6, clk); thru(xt, 44.7, clk)
                seg([(xt, 44.7), (xt - s * 0.3, 45.0), (xl, 45.0), (xl, 45.45)], I1, clk)
            else:                    # lane on In6 under the FPGA
                arcs([(xm, yv), (xa, yv), (xa, 44.3), (xl, 44.3), (xl, 44.6)], I6, clk)
W = [('G16', 38.9), ('G15', 39.3), ('F16', 39.7), ('F15', 40.1), ('E16', 40.5), ('E15', 40.9), ('D16', 41.3), ('C16', 41.7)]
flank(-1, 80.825, W, 'RN210', 'RN209', [(0, 26.7, 0), (8, 34.95, 1), (1, 42.7, 0), (9, 50.95, 1), (2, 58.7, 0), (10, 66.95, 1), (3, 74.7, 0)], (11, 'front', 82.95))
E_ = [('F1', 40.15), ('F2', 40.55), ('E1', 40.95), ('E2', 41.35), ('D1', 41.75), ('C1', 42.15), ('C2', 42.55), ('B1', 42.95)]
flank(+1, 92.825, E_, 'RN212', 'RN211', [(15, 146.95, 1), (7, 138.7, 0), (14, 130.95, 1), (6, 122.7, 0), (13, 114.95, 1), (5, 106.7, 0), (12, 98.95, 1)], (4, 'back', 90.7))
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn)
