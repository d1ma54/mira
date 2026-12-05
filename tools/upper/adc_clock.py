#!/usr/bin/env python3
"""adc_clock.py board : clock pairs FPGA -> AD9637 coupling capacitors -> ADC clock pins (step 6.2.3).
Capacitors lie horizontally with pad 1 on the line of their clock, so every clock line enters its pad straight (PM, 06.12).
Left (U401): C480 (CLK_P) at y 43.75, C481 (CLK_N) at y 44.22 west of it; In1 from the FPGA stubs below the pair D7, microvia in pad 1.
Right (U501): C580 (CLK_P) at y 29.9, C581 (CLK_N) at y 29.4 east of it; front, from the north stubs along the strip under the top edge;
SB_CLK_N passes over C580. Pad 2 -> ADC clock pin on the front."""
import sys,pcbnew
mm=pcbnew.ToMM; MM=pcbnew.FromMM
fn=sys.argv[1]; b=pcbnew.LoadBoard(fn); F,I1=pcbnew.F_Cu,pcbnew.In1_Cu
def P(ref,num):
    p=[q for q in b.FindFootprintByReference(ref).Pads() if q.GetNumber()==num][0]; return mm(p.GetPosition().x),mm(p.GetPosition().y),p.GetNet()
def place(ref,x,y,pad1_east):
    f=b.FindFootprintByReference(ref); f.SetPosition(pcbnew.VECTOR2I(MM(x),MM(y)))
    for rot in (0,90,180,270):
        f.SetOrientationDegrees(rot); x1,y1,_=P(ref,'1')
        if abs(y1-y)<1e-3 and ((x1>x)==pad1_east): return
    raise SystemExit('no orientation '+ref)
def stub_end(netcode,key):
    best=None
    for t in b.GetTracks():
        if t.Type()!=pcbnew.PCB_VIA_T and t.GetNetCode()==netcode:
            for q in (t.GetStart(),t.GetEnd()):
                c=(mm(q.x),mm(q.y))
                if best is None or key(c)<key(best): best=c
    return best
def track(pts,L,n,w):
    for (x1,y1),(x2,y2) in zip(pts,pts[1:]):
        if abs(x1-x2)+abs(y1-y2)<1e-6: continue
        t=pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(MM(x1),MM(y1))); t.SetEnd(pcbnew.VECTOR2I(MM(x2),MM(y2))); t.SetLayer(L); t.SetWidth(MM(w)); t.SetNet(n); b.Add(t)
def micro(x,y,n):
    v=pcbnew.PCB_VIA(b); v.SetViaType(pcbnew.VIATYPE_MICROVIA); v.SetLayerPair(F,I1); v.SetPosition(pcbnew.VECTOR2I(MM(x),MM(y))); v.SetWidth(F,MM(0.25)); v.SetDrill(MM(0.1)); v.SetNet(n); b.Add(v)
place('C480',65.4,43.75,True); place('C481',63.9,44.22,True)
place('C580',108.25,29.9,False); place('C581',109.75,29.4,False)
XT=70.0
for ref,step in (('C480',False),('C481',True)):
    x,y,n=P(ref,'1'); sx,sy=stub_end(n.GetNetCode(),lambda c:c[0])
    head=[(sx,sy)]+([(sx-0.1,sy+0.1)] if step else []); hy=head[-1][1]; xd=XT+(y-hy)
    track(head+[(xd,hy),(XT,y),(x,y)],I1,n,0.09); micro(x,y,n)
for ref in ('C580','C581'):
    x,y,n=P(ref,'1'); sx,sy=stub_end(n.GetNetCode(),lambda c:c[1])
    track([(sx,sy),(sx,y),(x,y)],F,n,0.1)
# pad 2 -> ADC clock pins (front)
def to_pin(ref,adc,pin,pts_fn):
    x,y,n=P(ref,'2'); px,py,_=P(adc,pin); track(pts_fn(x,y,px,py),F,n,0.1)
to_pin('C480','U401','10',lambda x,y,px,py:[(x,y),(x,py+0.66+abs(x-px)),(px,py+0.66),(px,py)])
to_pin('C481','U401','9', lambda x,y,px,py:[(x,y),(x,py+0.59+abs(px-x)),(px,py+0.59),(px,py)])   # into the pin straight from below, clear of pin 8
to_pin('C580','U501','10',lambda x,y,px,py:[(x,y),(x,py-0.44-abs(px-x)),(px,py-0.44),(px,py)])
to_pin('C581','U501','9', lambda x,y,px,py:[(x,y),(x,py-1.19-abs(x-px)),(px,py-1.19),(px,py)])
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn); print('saved')
