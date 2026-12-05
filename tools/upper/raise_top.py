#!/usr/bin/env python3
"""raise_top.py board DY : the board grows upwards by DY mm (05.12, PM: +1.7 mm for the JTAG header above the LVDS pairs).
Top edge y 30.0 -> 30.0-DY (side edges extended), zones touching the top edge extended, J201 moved up by DY on the same x."""
import sys,pcbnew
mm=pcbnew.ToMM; MM=pcbnew.FromMM
fn=sys.argv[1]; DY=float(sys.argv[2]); b=pcbnew.LoadBoard(fn); TOP=30.0
n=0
for d in b.GetDrawings():
    if d.GetLayer()!=pcbnew.Edge_Cuts: continue
    for get,set_ in ((d.GetStart,d.SetStart),(d.GetEnd,d.SetEnd)):
        p=get()
        if abs(mm(p.y)-TOP)<0.001: set_(pcbnew.VECTOR2I(p.x,MM(TOP-DY))); n+=1
print('edge points moved',n)
for z in b.Zones():
    if z.IsTeardropArea(): continue
    o=z.Outline(); k=0
    for i in range(o.TotalVertices()):
        v=o.CVertex(i)
        if abs(mm(v.y)-TOP)<0.001: o.SetVertex(i,pcbnew.VECTOR2I(v.x,MM(TOP-DY))); k+=1
    if k: print('zone',z.GetZoneName(),'vertices moved',k)
J=b.FindFootprintByReference('J201'); p=J.GetPosition(); J.SetPosition(pcbnew.VECTOR2I(p.x,p.y-MM(DY)))
print('J201 pin 1 now',round(mm(J.GetPosition().x),3),round(mm(J.GetPosition().y),3))
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn); print('saved')
