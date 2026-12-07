#!/usr/bin/env python3
"""flank_rip.py board.kicad_pcb : takes out the four lines that sealed lane ends at the south flanks of U201
(found by scout/lane_blockers.py): DAC_B8_F, DAC_A1_F, DAC_A10_F whole, DAC_CLK12 between its microvia at RN211 and its lane.
They are laid again by flank_route.py after the reference buses (ref_bus.py)."""
import sys, pcbnew
fn = sys.argv[1]; b = pcbnew.LoadBoard(fn); mm = pcbnew.ToMM; n = 0
for t in list(b.GetTracks()):
    k = t.GetNetname().split('/')[-1]; via = t.Type() == pcbnew.PCB_VIA_T
    if k in ('DAC_B8_F', 'DAC_A1_F', 'DAC_A10_F'): b.Remove(t); n += 1
    elif k == 'DAC_CLK12':
        if via:
            if t.GetViaType() == pcbnew.VIATYPE_THROUGH and mm(t.GetPosition().y) < 44.6: b.Remove(t); n += 1
        elif t.GetLayer() != pcbnew.B_Cu and max(mm(t.GetStart().y), mm(t.GetEnd().y)) < 44.59: b.Remove(t); n += 1
print('removed', n)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn)
