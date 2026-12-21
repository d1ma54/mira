#!/usr/bin/env python3
"""lvds_tune2.py board [tol] : length matching inside LVDS pairs with meanders distributed over the whole shorter line (step 6.2.3).
For every straight segment of the shorter line (0/45/90 deg, outside the FPGA package) the largest bump height that keeps 0.22 mm
to foreign copper and the number of bumps that fit are found; segments are filled until the skew is covered, the last group is
scaled to the rest. Bumps: 0.3 mm wide, 0.6 mm pitch, height 0.06-0.9 mm; each bump adds 2 x height."""
import sys,re,math,collections,pcbnew
sys.path.insert(0,'/home/dima54/Projects/mira-sandbox/work/restart/s3'); import geo
mm=pcbnew.ToMM; MM=pcbnew.FromMM
fn=sys.argv[1]; TOL=float(sys.argv[2]) if len(sys.argv)>2 else 0.05
SIDE=sys.argv[3] if len(sys.argv)>3 else 'S[AB]'   # SA (left), SB (right) or both
b=pcbnew.LoadBoard(fn); G=geo.Board(b)
rx=re.compile(r'/(%s)_(D[PN]\d|DCO_[PN]|FCO_[PN]|CLK_[PN])$'%SIDE)
def lengths():
    L=collections.defaultdict(float); N={}
    for t in b.GetTracks():
        m=rx.search(t.GetNetname())
        if m and t.Type()!=pcbnew.PCB_VIA_T: k=m.group(1)+'_'+m.group(2); L[k]+=mm(t.GetLength()); N[k]=t.GetNet()
    return L,N
def partner(n):
    a,s=n.split('_',1)
    if s.startswith('DP'): return a+'_DN'+s[2:]
    if s.endswith('_P'): return a+'_'+s[:-2]+'_N'
def inpkg(x,y): return 79.9<x<93.8 and 30.8<y<44.8
def path_for(ax,ay,ux,uy,vx,vy,sl,nb,a,sgn,bx,by):
    span=nb*0.6-0.3; s0=(sl-span)/2; pts=[(ax,ay)]
    for k in range(nb):
        px,py=ax+ux*(s0+0.6*k),ay+uy*(s0+0.6*k)
        pts+=[(px,py),(px+sgn*vx*a,py+sgn*vy*a),(px+ux*0.3+sgn*vx*a,py+uy*0.3+sgn*vy*a),(px+ux*0.3,py+uy*0.3)]
    return pts+[(bx,by)]
def pair_name(netname):
    m=re.search(r'_(DP|DN)(\d)$',netname)
    if m: return netname[:m.start()]+'_'+('DN' if m.group(1)=='DP' else 'DP')+m.group(2)
    m=re.search(r'_([PN])$',netname)
    if m: return netname[:-1]+('N' if m.group(1)=='P' else 'P')
def free(pts,netname,L,hw):
    pname=pair_name(netname)
    if any(inpkg(x,y) for x,y in pts): return False
    # only the bumps are new copper: pieces lying on the original straight line are not re-checked
    ax,ay=pts[0]; bx,by=pts[-1]; sl=math.hypot(bx-ax,by-ay) or 1
    def online(x,y): return abs((bx-ax)*(y-ay)-(by-ay)*(x-ax))/sl<1e-4
    for (x1,y1),(x2,y2) in zip(pts,pts[1:]):
        if online(x1,y1) and online(x2,y2): continue
        n=max(1,int(math.hypot(x2-x1,y2-y1)/0.02))
        for k in range(n+1):
            x,y=x1+(x2-x1)*k/n,y1+(y2-y1)*k/n
            if online(x,y): continue
            for lay,desc in G.block(x,y,netname,hw+0.22,[L]):
                if pname and desc.endswith(' '+pname) and not G.block(x,y,netname,hw+0.12,[L]): continue   # own pair: gap rule 0.1 (+0.02)
                return False
    return True
HS=[0.9,0.8,0.7,0.6,0.5,0.45,0.4,0.35,0.3,0.25,0.2,0.18,0.16,0.14,0.12,0.1,0.08,0.06]
L,N=lengths(); report=[]
for n in sorted(N):
    p=partner(n)
    if not p: continue
    d=L[n]-L[p]
    if abs(d)<=TOL: continue
    short=p if d>0 else n; need=abs(d); added=0.0; used=[]
    segs=[t for t in b.GetTracks() if t.Type() not in (pcbnew.PCB_VIA_T,pcbnew.PCB_ARC_T) and t.GetNetCode()==N[short].GetNetCode()]
    plans=[]
    for t in segs:
        ax,ay,bx,by=mm(t.GetStart().x),mm(t.GetStart().y),mm(t.GetEnd().x),mm(t.GetEnd().y); sl=math.hypot(bx-ax,by-ay)
        if sl<0.8 or not(abs(ax-bx)<1e-4 or abs(ay-by)<1e-4 or abs(abs(ax-bx)-abs(ay-by))<1e-3): continue
        nbmax=int((sl-0.5+0.3)/0.6)
        if nbmax<1: continue
        ux,uy=(bx-ax)/sl,(by-ay)/sl; vx,vy=-uy,ux; hw=mm(t.GetWidth())/2
        best=None
        for a in HS:
            for sgn in (1,-1):
                if free(path_for(ax,ay,ux,uy,vx,vy,sl,nbmax,a,sgn,bx,by),t.GetNetname(),t.GetLayer(),hw): best=(a,sgn); break
            if best: break
        if best: plans.append((2*best[0]*nbmax,t,(ax,ay,bx,by,ux,uy,vx,vy,sl,nbmax,best[0],best[1],hw)))
    plans.sort(key=lambda q:-q[0])
    for cap,t,(ax,ay,bx,by,ux,uy,vx,vy,sl,nbmax,a,sgn,hw) in plans:
        rest=need-added
        if rest<=0.005: break
        if cap>=rest:   # last group: fewest bumps at the allowed height, height scaled to the rest
            nb=max(1,math.ceil(rest/(2*a))); a=rest/(2*nb)
        else: nb=nbmax
        pts=path_for(ax,ay,ux,uy,vx,vy,sl,nb,a,sgn,bx,by)
        if not free(pts,t.GetNetname(),t.GetLayer(),hw): continue
        net=t.GetNet(); Ly=t.GetLayer(); w=mm(t.GetWidth()); b.Remove(t)
        for (x1,y1),(x2,y2) in zip(pts,pts[1:]):
            if abs(x1-x2)+abs(y1-y2)<1e-6: continue
            q=pcbnew.PCB_TRACK(b); q.SetStart(pcbnew.VECTOR2I(MM(x1),MM(y1))); q.SetEnd(pcbnew.VECTOR2I(MM(x2),MM(y2))); q.SetLayer(Ly); q.SetWidth(MM(w)); q.SetNet(net); b.Add(q); G.add_item(q)
        added+=2*a*nb; used.append((nb,round(a,3)))
    report.append((short,round(need,2),round(added,2),used))
for r in report: print('%-10s need %.2f added %.2f groups %s'%r)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn); print('saved')
