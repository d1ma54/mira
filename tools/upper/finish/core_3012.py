#!/usr/bin/env python3
"""core_3012.py IN OUT : 1.1 V to the core balls G6, G7, G9 of U201 (30.12.2026, found by the project manager). They hung on 0.1 mm tracks on In6: the area on B.Cu is in
three pieces, so half of the core current went through those tracks. In4 is empty under the FPGA: an area there joins all six vias, the tracks go away."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); n = 0; mm = lambda v: int(round(v * 1e6)); I4, I6 = b.GetLayerID('In4.Cu'), b.GetLayerID('In6.Cu')
for t in list(b.GetTracks()):
    if t.GetNetname() == '+1V1' and t.Type() != pcbnew.PCB_VIA_T and t.GetLayer() == I6 and t.GetStart().x > mm(80): b.Delete(t); n += 1
assert n == 12, n
for z in list(b.Zones()):
    if z.IsTeardropArea() and z.GetNetname() == '+1V1' and z.GetLayer() == I6 and z.GetBoundingBox().GetCenter().x > mm(80): b.Delete(z)
z = pcbnew.ZONE(b); z.SetLayer(I4); z.SetNet(b.FindNet('+1V1')); z.SetZoneName('+1V1 balls'); o = z.Outline(); o.NewOutline()
for x, y in ((85.1, 35.2), (86.3, 34.35), (89.0, 34.0), (89.75, 34.9), (89.75, 39.65), (85.1, 39.65)): o.Append(mm(x), mm(y))
z.SetLocalClearance(mm(.15)); z.SetMinThickness(mm(.1)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL); z.SetAssignedPriority(21)
z.SetCornerSmoothingType(pcbnew.ZONE_SETTINGS.CORNER_SMOOTHING_FILLET); z.SetCornerRadius(mm(.3)); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS); b.Add(z)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); p = z.GetFilledPolysList(I4); print('area on In4: pieces', p.OutlineCount(), 'mm2', round(p.Area() / 1e12, 2)); b.Save(sys.argv[2])
