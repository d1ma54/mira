#!/usr/bin/env python3
"""lvds_right.py board : LVDS pairs of the right scope ADC U501 -> FPGA stubs (step 6.2.2), mirror of lvds_left.py.
U501 is turned -90 deg: the pins facing the FPGA are on its west side (x 105.01); pair 7 goes to the top pins, pair 0 to the bottom ones.
Front: D7 (top pins), D6, D5, D4, DCO, FCO; In1: D3, D2, D1 (microvia at the pin end), D0 (under the bottom row, microvia in the pad)."""
import sys,pcbnew
mm=pcbnew.ToMM; MM=pcbnew.FromMM
fn=sys.argv[1]; b=pcbnew.LoadBoard(fn)
F,I1=pcbnew.F_Cu,pcbnew.In1_Cu
def pad(ref,num): p=[q for q in b.FindFootprintByReference(ref).Pads() if q.GetNumber()==num][0]; return mm(p.GetPosition().x),mm(p.GetPosition().y),p.GetNet()
X0=94.33
def stub(name,layer):
    for t in b.GetTracks():
        if t.Type()!=pcbnew.PCB_VIA_T and t.GetLayer()==layer and t.GetNetname().split('/')[-1]==name:
            for q in (t.GetStart(),t.GetEnd()):
                if abs(mm(q.x)-X0)<0.02: return mm(q.y)
    raise SystemExit('no stub '+name)
def track(pts,L,net,w):
    for (x1,y1),(x2,y2) in zip(pts,pts[1:]):
        t=pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(MM(x1),MM(y1))); t.SetEnd(pcbnew.VECTOR2I(MM(x2),MM(y2))); t.SetLayer(L); t.SetWidth(MM(w)); t.SetNet(net); b.Add(t)
def micro(x,y,net):
    v=pcbnew.PCB_VIA(b); v.SetViaType(pcbnew.VIATYPE_MICROVIA); v.SetLayerPair(F,I1); v.SetPosition(pcbnew.VECTOR2I(MM(x),MM(y))); v.SetWidth(F,MM(0.25)); v.SetDrill(MM(0.1)); v.SetNet(net); b.Add(v)
def plen(pts): return sum(((a[0]-c[0])**2+(a[1]-c[1])**2)**0.5 for a,c in zip(pts,pts[1:]))
XT=103.65; XM=104.2; L={}
for nm,pin in (('SB_DN7','15'),('SB_DP7','16')):          # top pins: DN7 at x 106.2 (outer), DP7 at 105.7
    x,y,net=pad('U501',pin); ys=stub(nm,F); pts=[(X0,ys),(x,ys),(x,y)]; track(pts,F,net,0.1); L[nm]=plen(pts)
for nm,pin in (('SB_DN6','17'),('SB_DP6','18'),('SB_DN5','19'),('SB_DP5','20'),('SB_DN4','21'),('SB_DP4','22'),('SB_DCO_N','23'),('SB_DCO_P','24'),('SB_FCO_N','25'),('SB_FCO_P','26')):
    x,y,net=pad('U501',pin); ys=stub(nm,F); xd=XT-(y-ys); pts=[(X0,ys),(xd,ys),(XT,y),(x,y)]; track(pts,F,net,0.1); L[nm]=plen(pts)
for nm,pin in (('SB_DN3','27'),('SB_DP3','28'),('SB_DN2','29'),('SB_DP2','30'),('SB_DN1','31'),('SB_DP1','32')):
    x,y,net=pad('U501',pin); ys=stub(nm,I1); xd=XT-(y-ys); pts=[(X0,ys),(xd,ys),(XT,y),(XM,y)]
    track(pts,I1,net,0.09); micro(XM,y,net); track([(XM,y),(x,y)],F,net,0.1); L[nm]=plen(pts)+abs(x-XM)
for nm,pin,yt,up in (('SB_DN0','33',42.1,None),('SB_DP0','34',42.6,42.1)):   # bottom pins: DN0 at x 105.7, DP0 at 106.2 (outer)
    x,y,net=pad('U501',pin); ys=stub(nm,I1)
    head=[(X0,ys)]+([(X0+0.1,ys+0.1)] if up else []); ys2=head[-1][1]; xd=XT-(yt-ys2)
    pts=head+[(xd,ys2),(XT,yt),(x,yt)]+([(x,up)] if up else [])
    track(pts,I1,net,0.09); micro(x,up or yt,net); L[nm]=plen(pts)+abs((up or yt)-y)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn)
print('lengths between the stub end and the pin (mm), pair skew:')
for p in '01234567':
    a,c=L['SB_DP'+p],L['SB_DN'+p]; print('  D%s P %.2f N %.2f skew %.2f'%(p,a,c,abs(a-c)))
for p in ('FCO','DCO'):
    a,c=L['SB_%s_P'%p],L['SB_%s_N'%p]; print('  %s P %.2f N %.2f skew %.2f'%(p,a,c,abs(a-c)))
print('saved')
