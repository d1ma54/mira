#!/usr/bin/env python3
"""lvds_left.py board : LVDS pairs of the left scope ADC U401 -> FPGA stubs (step 6.2.1).
Each line: horizontal from the FPGA stub end (x 79.33), 45 deg turn, horizontal to the ADC pin; the order of the lines is the
same at both ends on each layer, so neighbouring diagonals are parallel. Front: D0 (to the top pins), D1..D3, FCO, DCO.
In1: D4..D6 (microvia at the pin end, x 69.45, short front stub), D7 (under the bottom row, microvia in the pad)."""
import sys,pcbnew
mm=pcbnew.ToMM; MM=pcbnew.FromMM
fn=sys.argv[1]; b=pcbnew.LoadBoard(fn)
F,I1=pcbnew.F_Cu,pcbnew.In1_Cu
def pad(ref,num): p=[q for q in b.FindFootprintByReference(ref).Pads() if q.GetNumber()==num][0]; return mm(p.GetPosition().x),mm(p.GetPosition().y),p.GetNet()
def stub(name,layer):
    for t in b.GetTracks():
        if t.Type()!=pcbnew.PCB_VIA_T and t.GetLayer()==layer and t.GetNetname().split('/')[-1]==name:
            for q in (t.GetStart(),t.GetEnd()):
                if abs(mm(q.x)-79.33)<0.02: return mm(q.y)
    raise SystemExit('no stub '+name)
def track(pts,L,net,w):
    for (x1,y1),(x2,y2) in zip(pts,pts[1:]):
        t=pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(MM(x1),MM(y1))); t.SetEnd(pcbnew.VECTOR2I(MM(x2),MM(y2))); t.SetLayer(L); t.SetWidth(MM(w)); t.SetNet(net); b.Add(t)
def micro(x,y,net):
    v=pcbnew.PCB_VIA(b); v.SetViaType(pcbnew.VIATYPE_MICROVIA); v.SetLayerPair(F,I1); v.SetPosition(pcbnew.VECTOR2I(MM(x),MM(y))); v.SetWidth(F,MM(0.25)); v.SetDrill(MM(0.1)); v.SetNet(net); b.Add(v)
XT=70.0; X0=79.33; L={}
# pair 0: to the top pins 34 (P, x 67.45) and 33 (N, x 67.95)
for nm,pin in (('SA_DP0','34'),('SA_DN0','33')):
    x,y,net=pad('U401',pin); ys=stub(nm,F); track([(X0,ys),(x,ys),(x,y)],F,net,0.1); L[nm]=(X0-x)+(y-ys)
# front: east pins
for nm,pin in (('SA_DP1','32'),('SA_DN1','31'),('SA_DP2','30'),('SA_DN2','29'),('SA_DP3','28'),('SA_DN3','27'),('SA_FCO_P','26'),('SA_FCO_N','25'),('SA_DCO_P','24'),('SA_DCO_N','23')):
    x,y,net=pad('U401',pin); ys=stub(nm,F); xd=XT+(y-ys); track([(X0,ys),(xd,ys),(XT,y),(x,y)],F,net,0.1); L[nm]=(X0-xd)+(y-ys)*1.41421+(XT-x)
# In1: east pins via a microvia at the pin end
for nm,pin in (('SA_DP4','22'),('SA_DN4','21'),('SA_DP5','20'),('SA_DN5','19'),('SA_DP6','18'),('SA_DN6','17')):
    x,y,net=pad('U401',pin); ys=stub(nm,I1); xd=XT+(y-ys); xm=69.45
    track([(X0,ys),(xd,ys),(XT,y),(xm,y)],I1,net,0.09); micro(xm,y,net); track([(xm,y),(x,y)],F,net,0.1)
    L[nm]=(X0-xd)+(y-ys)*1.41421+(XT-xm)+(xm-x)
# In1: pair 7 under the bottom row, microvia in the pads 16 (P, x 67.95) and 15 (N, x 67.45)
for nm,pin,yt,up in (('SA_DP7','16',42.1,None),('SA_DN7','15',42.6,42.1)):
    x,y,net=pad('U401',pin); ys=stub(nm,I1)
    # the pair-7 stubs are 0.21 apart (BGA rule inside the package); outside, DN7 steps 0.1 down first
    head=[(X0,ys)]+([(X0-0.1,ys+0.1)] if up else []); ys2=head[-1][1]; xd=XT+(yt-ys2)
    pts=head+[(xd,ys2),(XT,yt),(x,yt)]+([(x,up)] if up else [])
    track(pts,I1,net,0.09); micro(x,up or yt,net)
    L[nm]=sum(((a[0]-c[0])**2+(a[1]-c[1])**2)**0.5 for a,c in zip(pts,pts[1:]))+abs((up or yt)-y)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn)
print('lengths between the stub end and the pin (mm), pair skew:')
for p in ('0','1','2','3','4','5','6','7'):
    a,c=L['SA_DP'+p],L['SA_DN'+p]; print('  D%s P %.2f N %.2f skew %.2f'%(p,a,c,abs(a-c)))
for p in ('FCO','DCO'):
    a,c=L['SA_%s_P'%p],L['SA_%s_N'%p]; print('  %s P %.2f N %.2f skew %.2f'%(p,a,c,abs(a-c)))
print('saved')
