#!/usr/bin/env python3
"""spi_stubs.py board : escape stubs of the AD9637 SPI / control balls of the FPGA (step 6.1, tail).
West: K14 (3rd row, microvia + In1), J15, K15 (2nd row), J16, K16 (outer row) — deepest first, so the outer stubs do not close the way.
East: mirrored. Each candidate path is checked against foreign copper (0.1 mm inside the package, 0.2 outside);
the first free one is used; stubs end 1.5 mm outside the outer ball column (like the 0.16.3 fan-out)."""
import sys,math,pcbnew
sys.path.insert(0,'/home/dima54/Projects/mira-sandbox/work/restart/s3'); import geo
mm=pcbnew.ToMM; MM=pcbnew.FromMM
fn=sys.argv[1]; G=geo.Board(fn); b=G.b
U=b.FindFootprintByReference('U201'); P={p.GetNumber():p for p in U.Pads()}
XS=sorted(set(round(mm(p.GetPosition().x),3) for p in U.Pads()))
W=0.09
def free_path(pts,L,net):
    for (x1,y1),(x2,y2) in zip(pts,pts[1:]):
        n=max(1,int(math.hypot(x2-x1,y2-y1)/0.02))
        for k in range(n+1):
            x=x1+(x2-x1)*k/n; y=y1+(y2-y1)*k/n
            inside=XS[0]-1.0<=x<=XS[-1]+1.0
            cl=0.1 if inside else 0.2
            if G.block(x,y,net,W/2+cl,[L]): return False
    return True
def add(pts,L,net):
    for (x1,y1),(x2,y2) in zip(pts,pts[1:]):
        t=pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(MM(x1),MM(y1))); t.SetEnd(pcbnew.VECTOR2I(MM(x2),MM(y2))); t.SetLayer(L); t.SetWidth(MM(W)); t.SetNet(b.FindNet(net)); b.Add(t); G.add_item(t)
def micro(x,y,net):
    if any(t.Type()==pcbnew.PCB_VIA_T and abs(mm(t.GetPosition().x)-x)<0.01 and abs(mm(t.GetPosition().y)-y)<0.01 for t in b.GetTracks()): return
    v=pcbnew.PCB_VIA(b); v.SetViaType(pcbnew.VIATYPE_MICROVIA); v.SetLayerPair(pcbnew.F_Cu,pcbnew.In1_Cu); v.SetPosition(pcbnew.VECTOR2I(MM(x),MM(y))); v.SetWidth(pcbnew.F_Cu,MM(0.25)); v.SetDrill(MM(0.1)); v.SetNet(b.FindNet(net)); b.Add(v); G.add_item(v)
done=[];fail=[]
for side,balls,s in (('W',('K14','K15','J15','K16','J16'),-1),('E',('K3','J3','K2','J2','K1','J1'),1)):   # deepest first
    xend=(XS[0]-1.5) if s<0 else (XS[-1]+1.5)
    for ball in balls:
        if ball not in P: continue
        p=P[ball]; net=p.GetNetname()
        if not net or net.startswith('unconnected') or net=='GND' or net.startswith('+'): continue
        if any(t.GetNetname()==net and t.Type()!=pcbnew.PCB_VIA_T for t in b.GetTracks()): continue   # already escaped
        x,y=mm(p.GetPosition().x),mm(p.GetPosition().y)
        col=round(abs(x-(XS[0] if s<0 else XS[-1]))/0.8)
        cands=[]
        if col==0: cands.append((pcbnew.F_Cu,[(x,y),(xend,y)]))
        if col==1:
            for ch in (y-0.4,y+0.4):
                cands.append((pcbnew.F_Cu,[(x,y),(x+s*0.4,ch),(xend,ch)]))
        for ch in (y,y-0.4,y+0.4):   # inner layer from a microvia in the ball
            cands.append((pcbnew.In1_Cu,[(x,y)]+([(x+s*0.4,ch)] if ch!=y else [])+[(xend,ch)]))
        ok=False
        for L,pts in cands:
            if free_path(pts,L,net):
                if L==pcbnew.In1_Cu: micro(x,y,net)
                add(pts,L,net); done.append((ball,net.split('/')[-1],b.GetLayerName(L))); ok=True; break
        if not ok: fail.append((ball,net.split('/')[-1]))
print('stubs',done); print('no free path',fail)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn); print('saved')
