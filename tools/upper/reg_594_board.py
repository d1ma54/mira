#!/usr/bin/env python3
"""reg_594_board.py board.kicad_pcb netlist.xml : registers become 74AHC594BQ on the board.
Values of the registers and the two reset pull resistors, nets SRx_OE_N -> SRx_CLR_N (pads and tracks), R231 / R237 pad 2 to GND."""
import sys, re, pcbnew, xml.etree.ElementTree as ET
fn, nl = sys.argv[1], sys.argv[2]; b = pcbnew.LoadBoard(fn)
ALL = list(b.GetTracks())                  # before nets are added
root = ET.parse(nl).getroot()
refs = [r for r in ['R231', 'R237'] + ['U%d' % n for n in range(220, 236)]]
val = {c.get('ref'): c.find('value').text for c in root.iter('comp')}
mpn = {c.get('ref'): fl.text for c in root.iter('comp') for fl in c.iter('field') if fl.get('name') == 'MPN' and c.get('ref') in refs}
want = {}
for net in root.iter('net'):
    for n in net.findall('node'):
        if n.get('ref') in refs or n.get('ref') == 'U201': want[(n.get('ref'), n.get('pin'))] = net.get('name')
P = '/FPGA, configuration, range registers/'
ren = {P + 'SRL_OE_N': P + 'SRL_CLR_N', P + 'SRR_OE_N': P + 'SRR_CLR_N'}
new = {}
for o, nname in ren.items():
    ni = pcbnew.NETINFO_ITEM(b, nname); b.Add(ni); new[o] = ni
nt = 0
for t in ALL:
    if t.GetNetname() in new: t.SetNet(new[t.GetNetname()]); nt += 1
npad = 0
for f in b.GetFootprints():
    r = f.GetReference()
    if r in refs and f.GetValue() != val[r]: f.SetValue(val[r])
    if r in mpn and f.HasField('MPN'): f.GetField('MPN').SetText(mpn[r])
    for p in f.Pads():
        if p.GetNetname() in new: p.SetNet(new[p.GetNetname()]); npad += 1
        w = want.get((r, p.GetNumber()))
        if w and '(' not in w and p.GetNetname() != w: p.SetNet(b.FindNet(w)); npad += 1
print('tracks', nt, 'pads', npad)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn)
