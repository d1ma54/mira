#!/usr/bin/env python3
"""clk_lane_vias.py board.kicad_pcb : last leg of the front-channel DAC clocks (run after clk_route.py).
For each front lane (In1) finds the nearest free site for a through via 0.45/0.3 (0.35 mm from any copper and pad
on all layers), brings the In6 trunk row to it and joins the In1 lane top."""
import sys, math, pcbnew
sys.path.insert(0, '/home/dima54/Projects/mira/tools/upper')
from pairlib import round_path, emit
MM = pcbnew.FromMM; mm = pcbnew.ToMM; V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
fn = sys.argv[1]; b = pcbnew.LoadBoard(fn); F, B, I1, I6 = pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu, pcbnew.In6_Cu
LANES = {8: (34.95, -1, 2), 9: (50.95, -1, 4), 10: (66.95, -1, 6), 15: (146.95, 1, 1), 14: (130.95, 1, 3), 13: (114.95, 1, 5), 12: (98.95, 1, 7)}
tr = []; vi = []; pads = []
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T: vi.append((mm(t.GetPosition().x), mm(t.GetPosition().y), mm(t.GetWidth(t.TopLayer())) / 2, t.TopLayer(), t.BottomLayer(), t.GetNetname()))
    else: tr.append((mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y), mm(t.GetWidth()) / 2, t.GetLayer(), t.GetNetname()))
for f in b.GetFootprints():
    for p in f.Pads():
        q = p.GetBoundingBox(); pads.append((mm(q.GetLeft()), mm(q.GetTop()), mm(q.GetRight()), mm(q.GetBottom()), p.GetNetname(), f.IsFlipped()))
def sd(px, py, a):
    x1, y1, x2, y2 = a[:4]; dx, dy = x2 - x1, y2 - y1; L = dx * dx + dy * dy
    k = 0 if L == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L)); return math.hypot(px - x1 - k * dx, py - y1 - k * dy)
def rd(px, py, r): return math.hypot(max(r[0] - px, 0, px - r[2]), max(r[1] - py, 0, py - r[3]))
def via_ok(x, y, net):
    R = 0.225 + 0.35 + 0.03
    return (all(sd(x, y, a) >= R + a[4] for a in tr if a[6] != net and abs(a[1] - y) < 80) and
            all(math.hypot(x - v[0], y - v[1]) >= R + v[2] for v in vi) and all(rd(x, y, p) >= R for p in pads))
def line_ok(pts, layer, net, clr):
    for (ax, ay), (cx, cy) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(cx - ax, cy - ay) / 0.05))
        for i in range(n + 1):
            x, y = ax + (cx - ax) * i / n, ay + (cy - ay) * i / n
            if any(sd(x, y, a) < clr + 0.05 + a[4] for a in tr if a[5] == layer and a[6] != net): return False
            if any(math.hypot(x - v[0], y - v[1]) < (0.35 if v[3] == F and v[4] == B else 0.2) + 0.05 + v[2] for v in vi if v[5] != net and (v[3] == F and v[4] == B or layer in (v[3], v[4]))): return False
            if layer == F and any(rd(x, y, p) < 0.2 + 0.05 for p in pads if not p[5] and p[4] != net): return False
    return True
def add(pts, layer, net): emit(b, round_path([(p[0], p[1], 0.15) for p in pts]), layer, b.FindNet(net), 0.1)
new = []
for c, (xl, s, row) in sorted(LANES.items()):
    net = '/Channels/DAC_CLK%d' % c; ytr = 41.0 + 0.38 * (row - 1)
    ends = [(a[0], a[1]) for a in tr if a[6] == net and a[5] == I6] + [(a[2], a[3]) for a in tr if a[6] == net and a[5] == I6]
    xe = min((e for e in ends if abs(e[1] - ytr) < 0.01), key=lambda e: s * -e[0])[0]      # open end of the trunk row
    top = min(min(a[1], a[3]) for a in tr if a[6] == net and a[5] == I1 and abs(a[0] - xl) < 0.01 and abs(a[2] - xl) < 0.01)
    best = None; cand = []
    for iy in range(0, 80):
        y = 44.45 - 0.05 * iy
        if y < ytr + 0.3: break
        for ix in range(-180, 181):
            x = xl + 0.05 * ix
            if s * (x - xe) >= 0: cand.append((abs(x - xl) + 0.5 * (44.45 - y), x, y))     # not beyond the open end of the row
    for cost, x, y in sorted(cand):                            # nearest site first; the clocks are in the DAC_Bus class: 0.28 to other tracks
        dx = x - xl
        if not via_ok(x, y, net): continue
        in6 = [(xe, ytr), (x, ytr), (x, y)]
        if not line_ok(in6, I6, net, 0.279): continue
        if abs(dx) < 1e-6: links = [('In1', [(xl, top), (x, y)])]
        else:
            g = 1 if dx > 0 else -1; yj = 44.2
            links = [('In1', [(xl, top), (xl, yj), (x - g * (yj - y), yj), (x, y)] if y < yj - 0.01 else [(xl, top), (xl, y), (x, y)]),
                     ('F', [(xl, top), (xl, 44.7), (x, 44.7), (x, y)])]
        for kind, pts in links:
            lay = I1 if kind == 'In1' else F
            if line_ok(pts, lay, net, 0.279) and (kind == 'In1' or line_ok([(xl, top - 0.2), (xl, top + 0.2)], I1, net, 0.275)):
                best = (cost, x, y, kind, pts, in6); break
        if best: break
    assert best, ('no site', c)
    _, x, y, kind, pts, in6 = best; print('CLK%d lane %.2f: via %.2f, %.2f, link on %s' % (c, xl, x, y, kind))
    add(in6, I6, net); add(pts, I1 if kind == 'In1' else F, net)
    if kind == 'F':
        m = pcbnew.PCB_VIA(b); m.SetPosition(V(xl, top)); m.SetNet(b.FindNet(net)); m.SetViaType(pcbnew.VIATYPE_MICROVIA)
        m.SetLayerPair(F, I1); m.SetWidth(F, MM(0.25)); m.SetDrill(MM(0.1)); b.Add(m); vi.append((xl, top, 0.125, F, I1, net))
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetNet(b.FindNet(net)); v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(F, B); v.SetWidth(F, MM(0.45)); v.SetDrill(MM(0.3)); b.Add(v); vi.append((x, y, 0.225, F, B, net))
    for seq, lay in ((in6, I6), (pts, I1 if kind == 'In1' else F)):
        for p, q in zip(seq, seq[1:]): tr.append((p[0], p[1], q[0], q[1], 0.05, lay, net))
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn)
