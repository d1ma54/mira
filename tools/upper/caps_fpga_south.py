#!/usr/bin/env python3
"""caps_fpga_south.py board.kicad_pcb [dy] : bulk capacitors C219..C223 (10u 0603, back side under the south edge of U201)
moved north by dy (default 1.0 mm). Their south pads (y 43.92-44.72) closed the back layer right above the lane ends of the
reference nets of U503; north of them the back layer is free up to y 40.3. The pads are not routed yet (power step)."""
import sys, pcbnew
fn = sys.argv[1]; dy = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
b = pcbnew.LoadBoard(fn)
for r in ('C219', 'C220', 'C221', 'C222', 'C223'):
    f = b.FindFootprintByReference(r); p = f.GetPosition(); f.SetPosition(pcbnew.VECTOR2I(p.x, p.y - pcbnew.FromMM(dy)))
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn)
