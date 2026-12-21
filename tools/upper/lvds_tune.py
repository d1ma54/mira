#!/usr/bin/env python3
"""lvds_tune.py board [tol] : length matching inside LVDS / ADC clock pairs (step 6.2.3).
For every pair with |P-N| > tol the shorter line gets a meander on one of its straight horizontal or vertical segments:
U-shaped bumps 0.3 mm wide at 0.6 mm pitch, height a (0.1-0.9), on 0/90 or 45 deg segments; added length 2a per bump, a = skew / (2n).
The segment and side are chosen where the whole meander keeps 0.2 mm (+0.02) to foreign copper on its layer."""
import sys,re,math,collections,pcbnew
sys.path.insert(0,'/home/dima54/Projects/mira-sandbox/work/restart/s3'); import geo
mm=pcbnew.ToMM; MM=pcbnew.FromMM
fn=sys.argv[1]; TOL=float(sys.argv[2]) if len(sys.argv)>2 else 0.1
b=pcbnew.LoadBoard(fn); G=geo.Board(b)
rx=re.compile(r'/(S[AB])_(D[PN]\d|DCO_[PN]|FCO_[PN]|CLK_[PN])$')
nets={}; L=collections.defaultdict(float)
for t in b.GetTracks():
    m=rx.search(t.GetNetname())
    if m and t.Type()!=pcbnew.PCB_VIA_T: k=m.group(1)+'_'+m.group(2); L[k]+=mm(t.GetLength()); nets[k]=t.GetNet()
def partner(n):
    a,s=n.split('_',1)
    if s.startswith('DP'): return a+'_DN'+s[2:]
    if s.endswith('_P'): return a+'_'+s[:-2]+'_N'
def free(pts,net,L,hw):
    for (x1,y1),(x2,y2) in zip(pts,pts[1:]):
        n=max(1,int(math.hypot(x2-x1,y2-y1)/0.02))
        for k in range(n+1):
            x=x1+(x2-x1)*k/n; y=y1+(y2-y1)*k/n
            if G.block(x,y,net,hw+0.22,[L]): return False
    return True
done=[];fail=[]
for n in sorted(nets):
    p=partner(n)
    if not p: continue
    d=L[n]-L[p]
    if abs(d)<=TOL: continue
    short=p if d>0 else n; need=abs(d); net=nets[short]
    segs=[t for t in b.GetTracks() if t.Type()==pcbnew.PCB_TRACK and t.GetNetCode()==net.GetNetCode()] if hasattr(pcbnew,'PCB_TRACK') else []
    segs=[t for t in b.GetTracks() if t.Type()!=pcbnew.PCB_VIA_T and t.Type()!=pcbnew.PCB_ARC_T and t.GetNetCode()==net.GetNetCode()]
    best=None
    for t in sorted(segs,key=lambda t:-t.GetLength()):
        ax,ay,bx,by=mm(t.GetStart().x),mm(t.GetStart().y),mm(t.GetEnd().x),mm(t.GetEnd().y)
        sl=math.hypot(bx-ax,by-ay)
        if sl<0.9 or not (abs(ax-bx)<1e-4 or abs(ay-by)<1e-4 or abs(abs(ax-bx)-abs(ay-by))<1e-3): continue   # 0/90 or 45 deg
        # keep the part under the FPGA (BGA rule area) out of it
        ux,uy=(bx-ax)/sl,(by-ay)/sl; vx,vy=-uy,ux; hw=mm(t.GetWidth())/2; Ly=t.GetLayer()
        for nb in range(1,int((sl-0.6)/0.6)+1):
            a=need/(2*nb)
            if a<0.1 or a>0.9: continue
            span=nb*0.6-0.3; s0=(sl-span)/2
            for sgn in (1,-1):
                pts=[(ax,ay)]
                for k in range(nb):
                    px,py=ax+ux*(s0+0.6*k),ay+uy*(s0+0.6*k)
                    pts+=[(px,py),(px+sgn*vx*a,py+sgn*vy*a),(px+ux*0.3+sgn*vx*a,py+uy*0.3+sgn*vy*a),(px+ux*0.3,py+uy*0.3)]
                pts.append((bx,by))
                if any(not(79.9<x<93.8) or not(30.8<y<44.8) for x,y in pts) and all(not(79.9<x<93.8 and 30.8<y<44.8) for x,y in pts):
                    if free(pts,short_net:=t.GetNetname(),Ly,hw):
                        cand=(nb,a,t,pts,Ly,mm(t.GetWidth()))
                        if best is None or cand[0]<best[0]: best=cand
            if best and best[0]==nb: break
        if best: break
    if not best: fail.append((short,round(need,2))); continue
    nb,a,t,pts,Ly,w=best; netobj=t.GetNet(); b.Remove(t)
    for (x1,y1),(x2,y2) in zip(pts,pts[1:]):
        if abs(x1-x2)+abs(y1-y2)<1e-6: continue
        q=pcbnew.PCB_TRACK(b); q.SetStart(pcbnew.VECTOR2I(MM(x1),MM(y1))); q.SetEnd(pcbnew.VECTOR2I(MM(x2),MM(y2))); q.SetLayer(Ly); q.SetWidth(MM(w)); q.SetNet(netobj); b.Add(q); G.add_item(q)
    done.append((short,round(need,2),nb,round(a,3),b.GetLayerName(Ly)))
print('meanders',done); print('no room',fail)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn); print('saved')
