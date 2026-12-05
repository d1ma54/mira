#!/usr/bin/env python3
"""clock_caps.py board left|right : ADC clock coupling capacitors lying horizontally with pad 1 on the clock line (PM 06.12),
pad 2 -> ADC clock pin on the front (from adc_clock.py, without the clock lines themselves)."""
import sys,pcbnew
mm=pcbnew.ToMM; MM=pcbnew.FromMM
fn=sys.argv[1]; side=sys.argv[2]; b=pcbnew.LoadBoard(fn); F=pcbnew.F_Cu
def P(ref,num):
    p=[q for q in b.FindFootprintByReference(ref).Pads() if q.GetNumber()==num][0]; return mm(p.GetPosition().x),mm(p.GetPosition().y),p.GetNet()
def place(ref,x,y,pad1_east):
    f=b.FindFootprintByReference(ref); f.SetPosition(pcbnew.VECTOR2I(MM(x),MM(y)))
    for rot in (0,90,180,270):
        f.SetOrientationDegrees(rot); x1,y1,_=P(ref,'1')
        if abs(y1-y)<1e-3 and ((x1>x)==pad1_east): return
    raise SystemExit('no orientation '+ref)
def track(pts,n):
    for (x1,y1),(x2,y2) in zip(pts,pts[1:]):
        if abs(x1-x2)+abs(y1-y2)<1e-6: continue
        t=pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(MM(x1),MM(y1))); t.SetEnd(pcbnew.VECTOR2I(MM(x2),MM(y2))); t.SetLayer(F); t.SetWidth(MM(0.1)); t.SetNet(n); b.Add(t)
def to_pin(ref,adc,pin,f):
    x,y,n=P(ref,'2'); px,py,_=P(adc,pin); track(f(x,y,px,py),n)
if side=='left':
    place('C480',65.4,43.75,True); place('C481',63.9,44.22,True)
    to_pin('C480','U401','10',lambda x,y,px,py:[(x,y),(x,py+0.66+abs(x-px)),(px,py+0.66),(px,py)])
    to_pin('C481','U401','9', lambda x,y,px,py:[(x,y),(x,py+0.59+abs(px-x)),(px,py+0.59),(px,py)])
else:
    place('C580',108.25,29.9,False); place('C581',109.75,29.4,False)
    to_pin('C580','U501','10',lambda x,y,px,py:[(x,y),(x,py-0.44-abs(px-x)),(px,py-0.44),(px,py)])
    to_pin('C581','U501','9', lambda x,y,px,py:[(x,y),(x,py-1.19-abs(x-px)),(px,py-1.19),(px,py)])
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn); print('saved')
