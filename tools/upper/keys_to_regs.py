#!/usr/bin/env python3
"""keys_to_regs.py board.kicad_pcb netlist.xml : BLEEDn / CONNn are driven by the channel register (Q7, Q3), not by the FPGA.
Removes every BLEED / CONN track above the register, taps the two lanes in the channel head and moves the DAC clock lane
jog below the register pads. Front channels 8..15: F / In1; back channels 0..7: mirrored, B / In6."""
import sys, re, pcbnew, xml.etree.ElementTree as ET
MM = pcbnew.FromMM; mm = pcbnew.ToMM; V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
fn, nl = sys.argv[1], sys.argv[2]; b = pcbnew.LoadBoard(fn)
esc = lambda n: re.sub(r'\(([^)]*)\)', lambda m: '(' + m.group(1).replace('/', '{slash}') + ')', n)
ALL = list(b.GetTracks())      # taken first: pcbnew cannot list tracks after new nets are added
# 1. pad nets of the FPGA and the registers from the netlist
want = {}
for net in ET.parse(nl).getroot().iter('net'):
    for n in net.findall('node'):
        if n.get('ref') == 'U201' or re.fullmatch(r'U2(2\d|3[0-5])', n.get('ref')): want[(n.get('ref'), n.get('pin'))] = esc(net.get('name'))
changed = 0
for (ref, pin), name in want.items():
    for p in b.FindFootprintByReference(ref).Pads():
        if p.GetNumber() == pin and p.GetNetname() != name:
            ni = b.FindNet(name)
            if ni is None: ni = pcbnew.NETINFO_ITEM(b, name); b.Add(ni)
            p.SetNet(ni); changed += 1
print('pad nets changed', changed)
# 2. remove BLEED / CONN copper above the tap, remember the lower end of each lane
YCUT = 50.6; low = {}; removed = 0
for t in ALL:
    m = re.fullmatch(r'/Channels/(BLEED|CONN)(\d+)', t.GetNetname())
    if not m: continue
    if t.Type() == pcbnew.PCB_VIA_T:
        if mm(t.GetPosition().y) < YCUT: b.Remove(t); removed += 1
        continue
    y1, y2 = mm(t.GetStart().y), mm(t.GetEnd().y)
    if min(y1, y2) < YCUT:
        if max(y1, y2) > YCUT and abs(t.GetStart().x - t.GetEnd().x) < 10:
            low[(m.group(1), int(m.group(2)))] = (mm(t.GetStart().x), max(y1, y2))
        b.Remove(t); removed += 1
print('removed', removed, 'lanes', len(low))
def seg(pts, layer, net, w=0.1):
    for a, c in zip(pts, pts[1:]):
        s = pcbnew.PCB_TRACK(b); s.SetStart(V(*a)); s.SetEnd(V(*c)); s.SetLayer(layer); s.SetWidth(MM(w)); s.SetNet(b.FindNet(net)); b.Add(s)
def micro(x, y, net, outer, inner):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetNet(b.FindNet(net)); v.SetViaType(pcbnew.VIATYPE_MICROVIA)
    v.SetLayerPair(outer, inner); v.SetWidth(outer, MM(0.25)); v.SetDrill(MM(0.1)); b.Add(v)
# 3. per channel, geometry given for channel 12 (register centre x 100.125)
for n in range(16):
    front = n >= 8
    X = (lambda x: x + 16.0 * (n - 12)) if front else (lambda x: 89.525 - (x - 100.125) + 16.0 * (n - 4))
    outer, inner = (pcbnew.F_Cu, pcbnew.In1_Cu) if front else (pcbnew.B_Cu, pcbnew.In6_Cu)
    bl, cn, ck = '/Channels/BLEED%d' % n, '/Channels/CONN%d' % n, '/Channels/DAC_CLK%d' % n
    xb, yb = low[('BLEED', n)]; xc, yc = low[('CONN', n)]
    assert abs(xb - X(101.26)) < 0.006 and abs(xc - X(101.56)) < 0.006, (n, xb, xc)
    seg([(xb, yb), (xb, 50.0), (X(101.375), 49.8), (X(101.375), 49.6)], inner, bl); micro(X(101.375), 49.6, bl, outer, inner)
    seg([(xc, yc), (xc, 50.55), (X(101.78), 50.33), (X(101.78), 49.05), (X(101.58), 48.85), (X(99.75), 48.85), (X(99.375), 49.225), (X(99.375), 49.55)], inner, cn)
    micro(X(99.375), 49.55, cn, outer, inner)
    # DAC clock lane: the jog from the outer lane to the inner one moves from under the register to below its pads
    xa, xi = X(98.95), X(99.475); done = 0
    for t in ALL:
        if t.GetNetname() != ck or t.Type() == pcbnew.PCB_VIA_T or t.GetLayer() != inner: continue
        s, e = (mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))
        near = lambda p, q: abs(p[0] - q[0]) < 0.006 and abs(p[1] - q[1]) < 0.006
        if (near(s, (xa, 48.775)) and near(e, (xi, 49.3))) or (near(e, (xa, 48.775)) and near(s, (xi, 49.3))): b.Remove(t); done += 1
        elif near(s, (xa, 48.775)) and abs(e[0] - xa) < 0.006: t.SetStart(V(xa, 50.2)); done += 1
        elif near(e, (xa, 48.775)) and abs(s[0] - xa) < 0.006: t.SetEnd(V(xa, 50.2)); done += 1
        elif near(s, (xi, 49.3)) and abs(e[0] - xi) < 0.006: t.SetStart(V(xi, 50.725)); done += 1
        elif near(e, (xi, 49.3)) and abs(s[0] - xi) < 0.006: t.SetEnd(V(xi, 50.725)); done += 1
    assert done == 3, (n, done)
    seg([(xa, 50.2), (xi, 50.725)], inner, ck)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(fn)
