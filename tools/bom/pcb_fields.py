#!/usr/bin/env python3
"""pcb_fields.py NETLIST.xml IN.kicad_pcb OUT.kicad_pcb : copies LCSC and Value from the schematic netlist to the footprints (hidden field)."""
import sys, pcbnew, xml.etree.ElementTree as T
C = {c.get('ref'): (c.findtext('value'), next((f.text or '' for f in c.iter('field') if f.get('name') == 'LCSC'), None)) for c in T.parse(sys.argv[1]).getroot().iter('comp')}
b = pcbnew.LoadBoard(sys.argv[2]); n = v = 0
for f in b.GetFootprints():
    val, code = C.get(f.GetReference(), (None, None))
    if val and f.GetValue() != val: f.SetValue(val); v += 1
    if code is None or (f.HasField('LCSC') and f.GetFieldText('LCSC') == code): continue
    new = not f.HasField('LCSC'); f.SetField('LCSC', code); n += 1
    if new:
        for q in f.GetFields():
            if q.GetName() == 'LCSC': q.SetVisible(False); q.SetLayer(pcbnew.B_Fab if f.IsFlipped() else pcbnew.F_Fab)
b.Save(sys.argv[3]); print('fields written', n, 'values', v)
