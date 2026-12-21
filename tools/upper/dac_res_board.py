#!/usr/bin/env python3
"""dac_res_board.py board.kicad_pcb netlist.xml : series resistor arrays RN201..RN212 on the board.
Adds the footprints with nets from the netlist, updates FPGA ball nets, moves C219/C220, trims the U201 courtyard
at the south edge. Routing is done by dac_res_route.py."""
import sys, pcbnew, xml.etree.ElementTree as ET
MM = pcbnew.FromMM; mm = pcbnew.ToMM; V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
LIB = '/home/dima54/Projects/mira/hardware/libraries/MIRA.pretty'
# ref: (x, y, back side, angle)
PLACE = {'RN201': (72.02, 43.75, False, 270), 'RN202': (73.58, 43.75, False, 270),
         'RN203': (89.58, 45.85, False, 270), 'RN204': (91.575, 45.85, False, 270),
         'RN205': (82.425, 45.85, True, 270), 'RN206': (84.625, 45.85, True, 270),
         'RN207': (100.07, 43.75, True, 270), 'RN208': (102.03, 43.75, True, 270),
         'RN209': (78.2, 42.0, False, 180), 'RN210': (78.2, 42.0, True, 180),
         'RN211': (95.455, 42.0, False, 0), 'RN212': (95.455, 42.0, True, 0)}
CRT_SOUTH = 45.35     # U201 courtyard south edge (was 45.845): body edge 44.83 + 0.52
fn, xml = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(fn); root = ET.parse(xml).getroot()
nets = {}; comps = {c.get('ref'): c for c in root.iter('comp')}
for net in root.iter('net'):
    for n in net.findall('node'): nets[(n.get('ref'), n.get('pin'))] = net.get('name').replace('/', '{slash}') if net.get('name').startswith(('Net-(', 'unconnected-(')) else net.get('name')
def netinfo(name):
    ni = b.FindNet(name)
    if ni is None:
        ni = pcbnew.NETINFO_ITEM(b, name); b.Add(ni)
    return ni
# FPGA balls
u = b.FindFootprintByReference('U201'); changed = {}
for p in u.Pads():
    new = nets.get(('U201', p.GetNumber()))
    if new is None or new == p.GetNetname(): continue
    if p.GetNetname().startswith('unconnected-') and new.startswith('unconnected-'): continue
    changed[p.GetNumber()] = (p.GetNetname(), new, p.GetPosition()); p.SetNet(netinfo(new))
print('FPGA balls with a new net:', len(changed))
# stubs that start on a changed ball: follow the copper and rename it
tracks = list(b.GetTracks()); n_ren = 0
for num, (old, new, pos) in changed.items():
    front = [pos]; seen = set()
    while front:
        q = front.pop()
        for t in tracks:
            if id(t) in seen or t.GetNetname() != old: continue
            if t.Type() == pcbnew.PCB_VIA_T:
                if t.GetPosition() == q: seen.add(id(t)); t.SetNet(netinfo(new)); n_ren += 1
            elif t.GetStart() == q or t.GetEnd() == q:
                seen.add(id(t)); t.SetNet(netinfo(new)); n_ren += 1
                front.append(t.GetEnd() if t.GetStart() == q else t.GetStart())
print('stub items renamed:', n_ren)
# arrays
for ref, (x, y, back, ang) in PLACE.items():
    if b.FindFootprintByReference(ref): raise SystemExit(ref + ' already on the board')
    c = comps[ref]; f = pcbnew.FootprintLoad(LIB, 'R_Array_Convex_4x0201'); b.Add(f)
    f.SetFPID(pcbnew.LIB_ID('MIRA', 'R_Array_Convex_4x0201')); f.SetReference(ref); f.SetValue(c.find('value').text)
    sp = c.find('sheetpath'); f.SetPath(pcbnew.KIID_PATH(sp.get('tstamps') + c.find('tstamps').text))
    f.SetSheetname(sp.get('names').rstrip('/') if sp.get('names') != '/' else '/'); f.SetSheetfile('fpga.kicad_sch')
    for fld in c.find('fields'):
        if fld.get('name') in ('LCSC', 'MPN'): f.SetField(fld.get('name'), fld.text or '')
    for fld in f.GetFields():
        if fld.GetName() in ('LCSC', 'MPN'): fld.SetVisible(False)
    f.SetPosition(V(x, y))
    if back: f.Flip(V(x, y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetOrientationDegrees(ang)
    f.Reference().SetTextSize(pcbnew.VECTOR2I(MM(0.5), MM(0.5))); f.Reference().SetTextThickness(MM(0.08)); f.Reference().SetVisible(False)
    for p in f.Pads():
        name = nets.get((ref, p.GetNumber()))
        if name: p.SetNet(netinfo(name))
# 10 uF capacitors that sit where the through vias of DAC bus A go (C219, C220 to the east end of the row; C221-C223 shifted)
for ref, x, ang in (('C219', 91.0, 90), ('C220', 92.45, 270), ('C221', 86.1, 90), ('C222', 87.55, 90), ('C223', 89.0, 90)):
    f = b.FindFootprintByReference(ref); f.SetPosition(V(x, mm(f.GetPosition().y))); f.SetOrientationDegrees(ang)
# U201 courtyard: south edge
n = 0
for g in u.GraphicalItems():
    if g.GetLayer() != pcbnew.F_CrtYd: continue
    s, e = g.GetStart(), g.GetEnd()
    if mm(s.y) > 45.5: g.SetStart(pcbnew.VECTOR2I(s.x, MM(CRT_SOUTH))); n += 1
    if mm(e.y) > 45.5: g.SetEnd(pcbnew.VECTOR2I(e.x, MM(CRT_SOUTH))); n += 1
print('courtyard points moved:', n)
b.Save(fn)
