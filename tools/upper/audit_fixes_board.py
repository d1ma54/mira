#!/usr/bin/env python3
"""audit_fixes_board.py board.kicad_pcb netlist.xml : board side of the fixes of AFE 0.18.2.
1. nets from the netlist: link clock / RX0 stubs at the FPGA, VCM_BUF and VX lanes of the scope drivers;
2. R496, R497, R596, R597 next to the buffer outputs;
3. U402 0.55 mm west, its divider and capacitors from the ADC (15 mm away) to its east side, as at U502; C497 and C597 at the supply pins;
4. MPN / Manufacturer / LCSC fields hidden on the silkscreen."""
import sys, pcbnew, xml.etree.ElementTree as ET
MM = pcbnew.FromMM; V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
LIB = '/home/dima54/Projects/mira/hardware/libraries/MIRA.pretty'
fn, xml = sys.argv[1:3]; b = pcbnew.LoadBoard(fn); root = ET.parse(xml).getroot()
comps = {c.get('ref'): c for c in root.iter('comp')}; want = {}
for net in root.iter('net'):
    n = net.get('name'); n = n.replace('/', '{slash}') if n.startswith(('Net-(', 'unconnected-(')) else n
    for k in net.findall('node'): want[k.get('ref'), k.get('pin')] = n
def netinfo(name):
    ni = b.FindNet(name)
    if ni is None: ni = pcbnew.NETINFO_ITEM(b, name); b.Add(ni)
    return ni
# 1. copper clusters follow the pads they touch; old nets are read before anything is renamed
conn = b.GetConnectivity(); plan = {}; pads = []
for p in b.GetPads():
    new = want.get((p.GetParentFootprint().GetReference(), p.GetNumber()))
    if new is None or new == p.GetNetname() or p.GetNetname().startswith('unconnected-'): continue
    pads.append((p, new)); st = [p]; seen = {p.m_Uuid.AsString()}
    while st:
        x = st.pop()
        for y in conn.GetConnectedItems(x):
            u = y.m_Uuid.AsString()
            if u in seen or y.GetNetCode() != p.GetNetCode(): continue
            seen.add(u); st.append(y)
            if y.Type() != pcbnew.PCB_PAD_T:
                assert plan.setdefault(u, (y, new))[1] == new, (y.GetNetname(), new)
for p, new in pads: p.SetNet(netinfo(new))
for y, new in plan.values(): y.SetNet(netinfo(new))
print('pads', len(pads), 'copper items', len(plan))
# 2, 3. placement
MOVE = {'U402': (40.54, None), 'R494': (43.3, 31.0), 'R495': (43.3, 32.09), 'C495': (43.3, 33.17), 'C496': (43.3, 34.27),
        'C497': (42.1, 30.15), 'C597': (133.8, 30.15)}      # decoupling at pin 8 (+2V8)
for r, (x, y) in MOVE.items():
    f = b.FindFootprintByReference(r); f.SetPosition(pcbnew.VECTOR2I(MM(x), f.GetPosition().y if y is None else MM(y)))
for r in ('C497', 'C597'):                                  # +2V8 pad towards pin 8
    f = b.FindFootprintByReference(r); q = {p.GetNumber(): p.GetPosition().x for p in f.Pads() if p.GetNumber()}
    if q['1'] > q['2']: f.SetOrientationDegrees(f.GetOrientationDegrees() + 180)
NEW = {'R496': (41.2, 37.5, 1), 'R497': (40.54, 30.15, 1), 'R596': (132.9, 37.5, -1), 'R597': (132.24, 30.15, -1)}   # last: side of pad 2
for r, (x, y, side) in NEW.items():
    assert b.FindFootprintByReference(r) is None
    c = comps[r]; f = pcbnew.FootprintLoad(LIB, 'R_0201_0603Metric'); b.Add(f)
    f.SetFPID(pcbnew.LIB_ID('MIRA', 'R_0201_0603Metric')); f.SetReference(r); f.SetValue(c.findtext('value'))
    sp = c.find('sheetpath'); f.SetPath(pcbnew.KIID_PATH(sp.get('tstamps') + c.findtext('tstamps')))
    ref = b.FindFootprintByReference(r[:2] + '94'); f.SetSheetname(ref.GetSheetname()); f.SetSheetfile(ref.GetSheetfile())
    f.SetPosition(V(x, y)); f.Flip(V(x, y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetOrientationDegrees(0); q = {p.GetNumber(): p for p in f.Pads() if p.GetNumber()}
    if (q['2'].GetPosition().x - q['1'].GetPosition().x) * side < 0: f.SetOrientationDegrees(180)
    for p in f.Pads():
        if p.GetNumber(): p.SetNet(netinfo(want[r, p.GetNumber()]))
    rt, t = ref.Reference(), f.Reference(); t.SetVisible(rt.IsVisible()); t.SetLayer(rt.GetLayer()); t.SetTextSize(rt.GetTextSize()); t.SetTextThickness(rt.GetTextThickness())
# 4. silkscreen
n = 0
for f in b.GetFootprints():
    for x in f.GetFields():
        if x.GetName() in ('MPN', 'Manufacturer', 'LCSC') and x.IsVisible(): x.SetVisible(False); n += 1
print('fields hidden', n); pcbnew.SaveBoard(fn, b)
