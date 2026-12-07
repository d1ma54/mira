#!/usr/bin/env python3
"""flip_adc_block.py board.kicad_pcb : AD7606B U301 / U302 go to the back side, everything that stood on the back side
under them (their capacitors, the clamp diodes of the scope inputs, ferrite, resistors) goes to the front side.
Each block is mirrored about the vertical axis through the centre of its ADC, so every part keeps its place relative to
the ADC pins. Tracks and vias of the back side inside the block are listed (they have to be laid again)."""
import sys, pcbnew
fn = sys.argv[1]; b = pcbnew.LoadBoard(fn); mm = pcbnew.ToMM
moved = []
for u in ('U301', 'U302'):
    f0 = b.FindFootprintByReference(u); bb = f0.GetBoundingBox(False, False); ax = f0.GetPosition().x
    x0, x1 = mm(bb.GetLeft()) - 0.7, mm(bb.GetRight()) + 0.7
    parts = [f for f in b.GetFootprints() if x0 < mm(f.GetPosition().x) < x1 and 29.8 < mm(f.GetPosition().y) < 45.2]      # both sides swap
    parts = [f for f in parts if f.GetReference() not in ('R494', 'R495', 'C495', 'C496')]      # stay on the back side west of U301, see below
    for f in parts:
        f.Flip(pcbnew.VECTOR2I(ax, f.GetPosition().y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT); moved.append(f.GetReference())
    print(u, 'axis x %.2f, parts' % mm(ax), len(parts))
# R494, R495, C495, C496 (reference divider at the west edge of U301) stay on the back side: turned 90 deg and set in one
# column x 43.05 between the courtyards of U402 (to x 42.34) and U301 (from x 43.76)
for r, y in (('R494', 31.36), ('R495', 32.87), ('C495', 34.38), ('C496', 35.89)):
    f = b.FindFootprintByReference(r); f.SetOrientationDegrees(f.GetOrientationDegrees() + 90); f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(43.05), pcbnew.FromMM(y)))
print('moved:', ' '.join(sorted(moved)))
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn)
