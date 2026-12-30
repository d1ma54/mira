#!/usr/bin/env python3
"""slotid_3012.py IN OUT : R232-R234 (slot number) 10k -> 1k on the board, as in the schematic (30.12.2026). During configuration the ECP5 pulls its pins down
with up to 150 uA: 10k left 1.8 V, 1k leaves 3.15 V."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
for r in ('R232', 'R233', 'R234'):
    f = b.FindFootprintByReference(r); assert f.GetValue() == '10k', (r, f.GetValue()); f.SetValue('1k'); n = 0
    for q in f.GetFields():
        if q.GetText() == 'C473048': q.SetText('C270365'); n += 1
    print(r, f.GetValue(), 'LCSC fields', n, [(q.GetName(), q.GetText()) for q in f.GetFields()])
pcbnew.SaveBoard(sys.argv[2], b)
