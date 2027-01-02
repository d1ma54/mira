#!/usr/bin/env python3
"""silk_080.py IN.kicad_pcb OUT.kicad_pcb : white print of Power 0.8.0. All names of 0.7.1 stay where they are; only the new and the moved parts at both outputs get theirs.
Small parts between the shunt and the limiter have no room for a name (as the other 0402 of the card), nor has R205. Places are in mm of the board file."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); FM = pcbnew.FromMM
def name(ref, t, x, y, a=0): t.SetVisible(True); t.SetTextSize(pcbnew.VECTOR2I(FM(.8), FM(.8))); t.SetTextThickness(FM(.12)); t.SetKeepUpright(True); t.SetTextAngleDegrees(a); t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER); t.SetPosition(pcbnew.VECTOR2I(FM(x), FM(y)))
f = b.FindFootprintByReference
for ref in ['R205'] + ['R%d' % n for n in range(219, 229)] + ['C%d' % n for n in range(233, 241)]: f(ref).Reference().SetVisible(False)
for ref, x, y, a in (('U207', 129.05, 84.18, 0), ('U208', 144.8, 84.18, 0), ('R211', 150.15, 79.9, 90)): name(ref, f(ref).Reference(), x, y, a)
for ref, x, y in (('TP104', 135.0, 84.18), ('TP105', 140.3, 84.05), ('TP112', 150.9, 84.05)): f(ref).Reference().SetVisible(False); v = f(ref).Value(); v.SetLayer(pcbnew.F_SilkS); name(ref, v, x, y)
for ref, x in (('D205', 125.1), ('D206', 140.85)): name(ref, f(ref).Reference(), x, 73.72); f(ref).Value().SetVisible(False)
for ref, x, y, a in (('R217', 132.5, 69.0, 0), ('C113', 129.2, 67.15, 90), ('C214', 124.23, 77.95, 90), ('R218', 148.25, 69.0, 0)): name(ref, f(ref).Reference(), x, y, a)
w = [d for d in b.GetDrawings() if isinstance(d, pcbnew.PCB_TEXT) and d.GetText().startswith('POWER SLOT ONLY') and d.GetLayer() == pcbnew.B_SilkS]; assert len(w) == 1; w[0].Move(pcbnew.VECTOR2I(FM(5.8), FM(1.3)))
b.Save(sys.argv[2])
