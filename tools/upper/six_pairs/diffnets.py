#!/usr/bin/env python3
"""diffnets.py NETLIST.xml BOARD [OUT] : pads whose net on the board differs from the schematic netlist (kicadxml). With OUT the free
pads get the name the schematic gives them (unconnected-(...)), so that the DRC parity test is clean; real differences are only listed."""
import sys, pcbnew, xml.etree.ElementTree as ET
b = pcbnew.LoadBoard(sys.argv[2]); want = {}
for n in ET.parse(sys.argv[1]).getroot().iter('net'):
    for k in n.iter('node'): want[(k.get('ref'), k.get('pin'))] = n.get('name')
bad = named = 0; free = lambda s: not s or s.startswith('unconnected-')
for f in b.GetFootprints():
    for p in f.Pads():
        w = want.get((f.GetReference(), p.GetNumber())); h = p.GetNetname()
        if w is None or w.replace('{slash}', '/') == h.replace('{slash}', '/'): continue
        if free(w) and free(h):
            if len(sys.argv) > 3:
                w = w.replace('/', '{slash}'); x = b.FindNet(w)
                if not x: b.Add(pcbnew.NETINFO_ITEM(b, w)); x = b.FindNet(w)
                p.SetNet(x)
            named += 1
        else: bad += 1; print('differs', f.GetReference(), p.GetNumber(), h, '->', w)
print('different pads', bad, 'free pads named' if len(sys.argv) > 3 else 'free pads with another name', named)
if len(sys.argv) > 3: b.Save(sys.argv[3])
