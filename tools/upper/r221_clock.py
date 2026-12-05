#!/usr/bin/env python3
"""r221_clock.py board : series resistor R221 of the 25 MHz oscillator Y201 moved off the U501 pins (it stood where the
In1 LVDS pairs D3 come up) to (101.2, 37.05), above the oscillator and under the front LVDS bundle; clock routed on F:
Y201 OUT (pin 3) -> R221 pin 1, R221 pin 2 -> stub of FPGA ball K1 (PCLKT7_0)."""
import sys,pcbnew
mm=pcbnew.ToMM; MM=pcbnew.FromMM
fn=sys.argv[1]; b=pcbnew.LoadBoard(fn); F=pcbnew.F_Cu
R=b.FindFootprintByReference('R221'); R.SetPosition(pcbnew.VECTOR2I(MM(101.2),MM(37.05)))
for rot in (90,-90,0,180):
    R.SetOrientationDegrees(rot); p2=[p for p in R.Pads() if p.GetNumber()=='2'][0]
    if mm(p2.GetPosition().y)<37.0: break
P={p.GetNumber():p for p in R.Pads() if p.GetNumber()}
y1=mm(P['1'].GetPosition().y); y2=mm(P['2'].GetPosition().y); print('R221 rot',R.GetOrientationDegrees(),'pin1 y',round(y1,3),'pin2 y',round(y2,3))
Y=b.FindFootprintByReference('Y201'); o=[p for p in Y.Pads() if p.GetNumber()=='3'][0]; ox,oy=mm(o.GetPosition().x),mm(o.GetPosition().y)
n2=P['2'].GetNet(); sx=sy=None
for t in b.GetTracks():
    if t.Type()!=pcbnew.PCB_VIA_T and t.GetNetCode()==n2.GetNetCode():
        for q in (t.GetStart(),t.GetEnd()):
            if sx is None or mm(q.x)>sx: sx,sy=mm(q.x),mm(q.y)
print('K1 stub end',sx,sy)
def track(pts,net,w=0.1):
    for (x1,y1),(x2,y2) in zip(pts,pts[1:]):
        t=pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(MM(x1),MM(y1))); t.SetEnd(pcbnew.VECTOR2I(MM(x2),MM(y2))); t.SetLayer(F); t.SetWidth(MM(w)); t.SetNet(net); b.Add(t)
# oscillator output: up from the pad, 45 deg to the resistor column, up into pin 1
track([(ox,oy),(ox,y1+(ox-101.2)),(101.2,y1)],P['1'].GetNet())
track([(101.2,y2),(101.2-(y2-sy),sy),(sx,sy)],n2)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn); print('saved')
