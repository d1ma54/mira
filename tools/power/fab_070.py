#!/usr/bin/env python3
"""fab_070.py IN.kicad_pcb OUT.kicad_pcb : what the factory needs on Power 0.7.0 (01.01.2027): inner copper under the card fingers, so that the card is as thick there as elsewhere;
bridges at the small parts that sit in solid supply copper; notes for the fab on the comment layer beside the card."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm, FM = pcbnew.ToMM, pcbnew.FromMM; X0, Y0 = 20.0, 50.05; V = lambda x, y: pcbnew.VECTOR2I(FM(x + X0), FM(y + Y0)); I1, I2 = b.GetLayerID('In1.Cu'), b.GetLayerID('In2.Cu')
def poly(p): s = pcbnew.SHAPE_POLY_SET(); s.NewOutline(); [s.Append(V(*q)) for q in p]; return s
box = lambda x0, y0, x1, y1: poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
Z = [z for z in b.Zones() if not z.GetIsRuleArea()]; gnd1 = next(z for z in Z if z.GetNetname() == 'GND' and z.IsOnLayer(I1))
ed = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(ed, True); inner = pcbnew.SHAPE_POLY_SET(ed); inner.Inflate(-FM(.8), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, FM(.01))
low = pcbnew.SHAPE_POLY_SET(inner); low.BooleanIntersection(box(-1, 34.5, 135, 41)); o = gnd1.Outline(); o.BooleanAdd(low); o.Simplify(); print('In1 ground outlines', o.OutlineCount())
strip = pcbnew.SHAPE_POLY_SET(inner); strip.BooleanIntersection(box(-1, 35.75, 135, 41))
for x0, x1 in ((5.75, 11.45), (23.0, 28.4), (125.65, 129.7)): strip.BooleanAdd(box(x0, 34.35, x1, 36.5))      # down from the vias of the ground contacts, where no supply layer is in the way
strip.Simplify()
for k in range(strip.OutlineCount()):
    z = pcbnew.ZONE(b); z.SetLayer(I2); z.SetNet(b.FindNet('GND')); z.SetAssignedPriority(6); z.SetLocalClearance(gnd1.GetLocalClearance()); z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL); z.SetMinThickness(gnd1.GetMinThickness()); z.SetZoneName('thickness under the fingers')
    z.Outline().NewOutline(); q = strip.Outline(k); [z.Outline().Append(q.CPoint(i)) for i in range(q.PointCount())]; b.Add(z)
print('In2 ground under the fingers', strip.OutlineCount()); n = 0
POW = [z for z in Z if z.GetNetname() not in ('GND', '+3V3_AON') and (z.IsOnLayer(pcbnew.F_Cu) or z.IsOnLayer(pcbnew.B_Cu))]
for z in POW: z.SetThermalReliefGap(FM(.25)); z.SetThermalReliefSpokeWidth(FM(.5))
for f in b.GetFootprints():                                   # a small part with one pad in solid copper stands up in the oven
    i = str(f.GetFPID().GetLibItemName())
    if not any(k in i for k in ('_0402_', '_0603_', 'LED_0603')): continue
    for p in f.Pads():
        if any(z.GetNetname() == p.GetNetname() and z.IsOnLayer(pcbnew.B_Cu if f.IsFlipped() else pcbnew.F_Cu) and z.Outline().Collide(p.GetPosition(), 0) for z in POW): p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_THERMAL); n += 1
print('bridges at', n, 'pads')
NOTE = """FAB NOTES, MIRA Power ${VERSION}
1. 4 layers, FR-4 Tg 150 or higher, copper 35 um on all layers.
2. Thickness 1.40 +-0.10 mm, measured over the gold fingers (inner copper runs under them on purpose).
3. Fingers: hard gold 0.76 um (30 u") over nickel. The rest: ENIG.
4. NO bevel at the card edge. Inner copper is 0.8 mm away from the edge.
5. Card outline and key notch: +-0.10 mm. The notches fit a DDR4 DIMM-288 socket.
6. One solder mask window over all fingers, open to the edge: no mask between the fingers.
7. 0.25 mm holes (own drill, 49 pieces) in the pads under U101, U201, U203, U303: resin filled, copper capped, IPC-4761 type VII. All other vias: 0.30 mm, covered by the mask.
8. Smallest track and gap 0.20 mm. Smallest hole 0.25 mm.
9. Panel tabs: on the upper edge only 18-26 mm from the left corner and the last 4 mm at the right corner, on the short edges only higher than 18 mm above the finger edge. Nowhere else, never on the finger edge.
10. Conductors for plating the fingers: cut off without burrs after plating."""
t = pcbnew.PCB_TEXT(b); t.SetText(NOTE); t.SetLayer(b.GetLayerID('Cmts.User')); t.SetTextSize(pcbnew.VECTOR2I(FM(1.5), FM(1.5))); t.SetTextThickness(FM(.2)); t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT); t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_TOP); t.SetPosition(V(0, 45)); b.Add(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(sys.argv[2]); print('saved')
