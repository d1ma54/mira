#!/usr/bin/env python3
"""sch_0101.py : one-time edit of the Power sheets, 0.4.0 -> 0.5.0: C337 (100n 100V) from the input of U303 to its own ground, which is -18 V; C104 for 50 V.
Uses the helpers of sch_3112.py. Edits the files in place."""
import os
H0 = os.path.dirname(os.path.abspath(__file__)); T = open(os.path.join(H0, 'sch_3112.py')).read(); i = T.index('# ---- slot, input'); T = T[:i]
for a, b in (("'review3112-%d'", "'caps0101-%d'"), ('"2026-12-31"', '"2027-01-01"')):
    assert T.count(a) == 1, a; T = T.replace(a, b)
exec(T)
a = Sheet('slot.kicad_sch'); a.val('C104', '100u 50V', 'C165974', 'EEEFTH101XAP'); a.save()
a = Sheet('analog.kicad_sch')
a.cut('wire', (114.3, 190.5, 114.3, 220.98), (114.3, 220.98, 114.3, 222.25), (114.3, 229.87, 114.3, 231.14), (114.3, 231.14, 114.3, 246.38)); a.cut('junction', (114.3, 190.5), (114.3, 246.38))
c = a.sym('C322'); a.move(c, 110.49, 203.2); a.text(c, 'Reference', 107.95, 201.93, 'right'); a.text(c, 'Value', 107.95, 204.47, 'right')
a.add('C322', 'C337', '100n 100V', 118.11, 231.14, 'C_0603_1608Metric', 'C113803', 'CC0603KRX7R0BB104'); c = a.sym('C337'); a.text(c, 'Reference', 115.57, 229.87, 'right'); a.text(c, 'Value', 115.57, 232.41, 'right')
a.wire((110.49, 190.5), (110.49, 199.39)); a.wire((110.49, 207.01), (110.49, 209.55), (104.14, 209.55), (104.14, 246.38)); a.wire((118.11, 190.5), (118.11, 227.33)); a.wire((118.11, 234.95), (118.11, 246.38))
a.junction((110.49, 190.5), (118.11, 190.5), (104.14, 246.38), (118.11, 246.38))
a.note('Voltage across the switch and C322', 'Voltage across the switch, C322 and C337: 30 V + 18 V = 48 V (switch 60 V, capacitors 100 V).'); a.save()
