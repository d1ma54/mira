#!/usr/bin/env python3
"""adc_clock.py board : clock pairs FPGA -> AD9637 coupling capacitors (step 6.2.3).
SA_CLK (left): In1 from the FPGA stubs, below the pair D7: horizontal, 45 deg, horizontal; microvia in pad 1 of C480 / C481.
SB_CLK (right): front, from the north stubs over the FPGA along the strip under the top edge, down into pad 1 of C580 / C581."""
import sys,pcbnew
mm=pcbnew.ToMM; MM=pcbnew.FromMM
fn=sys.argv[1]; b=pcbnew.LoadBoard(fn); F,I1=pcbnew.F_Cu,pcbnew.In1_Cu
def net(n): return [x for x in b.GetNetsByName().values() if x.GetNetname().split('/')[-1]==n][0] if False else b.FindNet('/'+n) or b.FindNet(n)
def pad(ref,num): p=[q for q in b.FindFootprintByReference(ref).Pads() if q.GetNumber()==num][0]; return mm(p.GetPosition().x),mm(p.GetPosition().y),p.GetNet()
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
        t=pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(MM(x1),MM(y1))); t.SetEnd(pcbnew.VECTOR2I(MM(x2),MM(y2))); t.SetLayer(L); t.SetWidth(MM(w)); t.SetNet(n); b.Add(t)
def micro(x,y,n):
    v=pcbnew.PCB_VIA(b); v.SetViaType(pcbnew.VIATYPE_MICROVIA); v.SetLayerPair(F,I1); v.SetPosition(pcbnew.VECTOR2I(MM(x),MM(y))); v.SetWidth(F,MM(0.25)); v.SetDrill(MM(0.1)); v.SetNet(n); b.Add(v)
XT=70.0
for ref,yt,step in (('C480',43.75,False),('C481',44.22,True)):   # DAC_CLK lane ends at y 44.6 need 0.28; C480 microvia needs 0.2
    x,y,n=pad(ref,'1'); sx,sy=stub_end(n.GetNetCode(),lambda c:c[0])      # west end of the In1 stub
    head=[(sx,sy)]+([(sx-0.1,sy+0.1)] if step else []); hy=head[-1][1]; xd=XT+(yt-hy)
    pts=head+[(xd,hy),(XT,yt),(x,yt)]+([(x,y)] if abs(yt-y)>1e-6 else [])
    track(pts,I1,n,0.09); micro(x,y,n)
for ref,yh in (('C580',29.9),('C581',29.5)):
    x,y,n=pad(ref,'1'); sx,sy=stub_end(n.GetNetCode(),lambda c:c[1])       # north end of the front stub
    track([(sx,sy),(sx,yh),(x,yh),(x,y)],F,n,0.1)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn); print('saved')
