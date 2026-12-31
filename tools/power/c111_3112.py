"""C111 at the input of U101: the track of the 24 V input ran past the pad, turned round it and came back to it from below, because the via to U101 stands 0.455 mm to the right.
C111 moves right by that much, and the 24 V go straight: up into the middle of its pad, through it and on into the via. Its ground track moves along.

/usr/bin/python3 tools/power/c111_3112.py hardware/Power/MIRA_Power.kicad_pcb"""
import math
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.FromMM; P = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y)); B = pcbnew.B_Cu; W = mm(.2); DX, X = .455, 37.35
f = b.FindFootprintByReference("C111"); assert f.GetPosition() == P(37.72, 69.6), f.GetPosition()
f.Move(P(DX, 0))
f.Reference().Move(P(-DX, 0))                                                   # its number stays where it was, clear of the number of R118
b.FindFootprintByReference("R118").Reference().Move(P(.2, 0))
for i in b.GetDrawings():                                                      # its drawing for the atlas, on the user layers
    if i.GetParentGroup() and i.GetParentGroup().GetName() == "atlas C111":
        i.Move(P(DX, 0))
IN, GND = "Net-(D101-A1)", "GND"; near = lambda t, x0, x1, y0, y1: all(mm(x0) <= p.x <= mm(x1) and mm(y0) <= p.y <= mm(y1) for p in (t.GetStart(), t.GetEnd()))
old = [t for t in b.GetTracks() if t.GetClass() != "PCB_VIA" and t.GetLayer() == B and (t.GetNetname() == IN and (near(t, 36, 37.4, 68, 75.4) or near(t, 26, 36.2, 75.3, 75.4)) or t.GetNetname() == GND and near(t, 38.5, 39.7, 69.5, 70.7))]
assert len(old) == 15, len(old)
for t in old:
    b.Delete(t)


def line(net, *p):
    for a, c in zip(p, p[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(W); t.SetLayer(B); t.SetNet(b.FindNet(net)); b.Add(t)


def arc(net, a, m, c):
    t = pcbnew.PCB_ARC(b); t.SetStart(P(*a)); t.SetMid(P(*m)); t.SetEnd(P(*c)); t.SetWidth(W); t.SetLayer(B); t.SetNet(b.FindNet(net)); b.Add(t)


q = math.sqrt(.5); R = .8
line(IN, (26.512, 75.35), (X - R, 75.35)); arc(IN, (X - R, 75.35), (X - R + R * q, 75.35 - R + R * q), (X, 75.35 - R)); line(IN, (X, 75.35 - R), (X, 69.6), (X, 68.75))
r = .4; line(GND, (39.0, 69.6), (39.0, 70.25)); arc(GND, (39.0, 70.25), (39.0 + r - r * q, 70.25 + r * q), (39.0 + r, 70.65)); line(GND, (39.0 + r, 70.65), (39.6, 70.65))
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(sys.argv[1]); print("done")
