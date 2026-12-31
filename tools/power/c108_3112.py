"""C108 at the switch line of U103: its track only grazed the rounded turn of the wide one (0.007 mm of common copper). It now runs into the straight part of the line, and an arc
leads it to the other side too, as at every other joint of the card. Found by the atlas of the card (docs/atlas/afe/flow.py checks that every pad is reached).

/usr/bin/python3 tools/power/c108_3112.py hardware/Power/MIRA_Power.kicad_pcb"""
import math
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.FromMM; P = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))
t = next(t for t in b.GetTracks() if t.GetNetname() == "Net-(U103-SW)" and t.GetClass() == "PCB_TRACK" and P(49.4, 69.1) in (t.GetStart(), t.GetEnd()) and t.GetWidth() == mm(.2))
(t.SetEnd if t.GetEnd() == P(49.4, 69.1) else t.SetStart)(P(48.6, 69.1))
R = .8; a = pcbnew.PCB_ARC(b); a.SetStart(P(50.2, 69.1)); a.SetEnd(P(49.4, 68.3)); a.SetMid(P(50.2 - R * math.sin(math.pi / 4), 68.3 + R * math.cos(math.pi / 4))); a.SetWidth(mm(.2)); a.SetLayer(t.GetLayer()); a.SetNet(t.GetNet()); b.Add(a)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(sys.argv[1]); print("done")
