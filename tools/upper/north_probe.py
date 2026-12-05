#!/usr/bin/env python3
"""north_probe.py board [--save] : feasibility probe of the FPGA (U201) north-side escape (step 6.1, probe).
North set = used signal balls whose nearest package side is north (ties to W/E included).
Ring 0-1 (rows T, R) escape on F, if F is full - microvia in the ball and In1; deeper rings: microvia and In1.
Grid search (0.05 mm, 0/45/90 moves) from the ball to any point beyond the package side (x < 79.3 or x > 94.3).
Track 0.09 mm; clearance 0.1 inside the package outline (BGA rule), 0.2 outside; copper-to-edge 0.25.
Reserved: future microvias in all other inner signal balls (In1), via pads in inner power/ground balls (all layers).
This is a feasibility count, not the final routing style."""
import sys,math,heapq,re,pcbnew
sys.path.insert(0,'/home/dima54/Projects/mira-sandbox/work/restart/s3'); import geo
mm=pcbnew.ToMM; MM=pcbnew.FromMM
fn=sys.argv[1]; _b=pcbnew.LoadBoard(fn)
SHIFT=float(next((a.split('=')[1] for a in sys.argv if a.startswith('--shift=')),'0'))
if SHIFT:   # what-if: FPGA moved down by SHIFT mm, in memory only (never saved together with --save)
    assert '--save' not in sys.argv
    _u=_b.FindFootprintByReference('U201'); _p=_u.GetPosition(); _u.SetPosition(pcbnew.VECTOR2I(_p.x,_p.y+MM(SHIFT)))
G=geo.Board(_b); b=G.b
U=b.FindFootprintByReference('U201'); pads=list(U.Pads())
XS=sorted(set(round(mm(p.GetPosition().x),3) for p in pads)); YS=sorted(set(round(mm(p.GetPosition().y),3) for p in pads))
BX0,BX1,BY0,BY1=XS[0]-1.0,XS[-1]+1.0,YS[0]-1.0,YS[-1]+1.0          # package outline 14 x 14
EDGE=mm(b.GetBoardEdgesBoundingBox().GetTop())
def ring(p):
    x,y=mm(p.GetPosition().x),mm(p.GetPosition().y)
    return {'N':round((y-YS[0])/0.8),'W':round((x-XS[0])/0.8),'E':round((XS[-1]-x)/0.8),'S':round((YS[-1]-y)/0.8)}
def used(n): return n and not n.startswith('unconnected') and n!='GND' and not n.startswith('+') and 'VCC' not in n
north=[p for p in pads if used(p.GetNetname()) and ring(p)['N']<=min(ring(p)['W'],ring(p)['E'],ring(p)['S'])]
if '--nwe' in sys.argv:   # north, west and east sides together (south goes down into the lane ends, separate)
    north=[p for p in pads if used(p.GetNetname()) and min(ring(p)['N'],ring(p)['W'],ring(p)['E'])<=ring(p)['S']]
# reserved items
res={pcbnew.F_Cu:[],pcbnew.In1_Cu:[]}
for p in pads:
    x,y=mm(p.GetPosition().x),mm(p.GetPosition().y); r=min(ring(p).values()); n=p.GetNetname()
    if r>=2 and used(n): res[pcbnew.In1_Cu].append((x,y,0.125,n))
    if r>=2 and (n=='GND' or n.startswith('+') or 'VCC' in n): res[pcbnew.In1_Cu].append((x,y,0.25,n)); res[pcbnew.F_Cu].append((x,y,0.25,n))
X0,X1,Y0,Y1,ST=77.0,96.6,30.0,45.0+SHIFT,0.05
NX,NY=int((X1-X0)/ST)+1,int((Y1-Y0)/ST)+1
def inside(x,y): return BX0<=x<=BX1 and BY0<=y<=BY1
added={pcbnew.F_Cu:[],pcbnew.In1_Cu:[]}   # (x1,y1,x2,y2,net) of probe tracks
def segd(px,py,x1,y1,x2,y2):
    dx,dy=x2-x1,y2-y1; L=dx*dx+dy*dy; t=0 if L==0 else max(0,min(1,((px-x1)*dx+(py-y1)*dy)/L)); return math.hypot(px-x1-t*dx,py-y1-t*dy)
base_cache={}
def blocked(i,j,L,net):
    x,y=X0+i*ST,Y0+j*ST
    if y<EDGE+0.25+0.045: return True
    cl=0.1 if inside(x,y) else 0.2; need=0.045+cl
    k=(i,j,L,net)
    if k not in base_cache:
        bl=[q for q in G.block(x,y,net,need,[L])]
        r=any(math.hypot(x-rx,y-ry)<rr+need for rx,ry,rr,rn in res[L] if rn!=net)
        base_cache[k]=bool(bl) or r
    if base_cache[k]: return True
    return any(segd(x,y,*s[:4])<0.045+0.045+cl for s in added[L] if s[4]!=net)
def route(p,force=None):
    n=p.GetNetname(); x,y=mm(p.GetPosition().x),mm(p.GetPosition().y); rg=min(ring(p).values())
    L=force or (pcbnew.F_Cu if rg<=1 else pcbnew.In1_Cu)
    si,sj=round((x-X0)/ST),round((y-Y0)/ST)
    dist={(si,sj):0}; prev={}; pq=[(0,si,sj)]
    D=[(1,0,1),(-1,0,1),(0,1,1),(0,-1,1),(1,1,1.414),(1,-1,1.414),(-1,1,1.414),(-1,-1,1.414)]
    while pq:
        d,i,j=heapq.heappop(pq)
        if d>dist[(i,j)]: continue
        cx=X0+i*ST
        if cx<BX0-0.7 or cx>BX1+0.7:
            path=[(i,j)]
            while path[-1] in prev: path.append(prev[path[-1]])
            return L,[(X0+a*ST,Y0+c*ST) for a,c in reversed(path)]
        for di,dj,w in D:
            a,c=i+di,j+dj
            if not(0<=a<NX and 0<=c<NY): continue
            # never cross the southern half: the probe is about the north side
            if DEEP and Y0+c*ST>YS[0]+0.8*DEEP+0.4 and inside(X0+a*ST,Y0+c*ST): continue
            nd=d+w+(0.3 if (i,j) in prev and (i-prev[(i,j)][0],j-prev[(i,j)][1])!=(di,dj) else 0)
            if nd<dist.get((a,c),1e9) and ((a,c)==(si,sj) or math.hypot(X0+a*ST-x,Y0+c*ST-y)<0.2 or not blocked(a,c,L,n)):
                dist[(a,c)]=nd; prev[(a,c)]=(i,j); heapq.heappush(pq,(nd,a,c))
    return L,None
def simplify(pts):
    out=[pts[0]]
    for k in range(1,len(pts)-1):
        a,bq,c=out[-1],pts[k],pts[k+1]
        if abs((bq[0]-a[0])*(c[1]-a[1])-(bq[1]-a[1])*(c[0]-a[0]))>1e-9: out.append(bq)
    out.append(pts[-1]); return out
DEEP=int(next((a.split("=")[1] for a in sys.argv if a.startswith("--deep=")),"0")) or 0
order=sorted(north,key=lambda p:(min(ring(p).values()),min(ring(p)['W'],ring(p)['E'])))
ok=[];fail=[]
for p in order:
    L,path=route(p)
    if not path and min(ring(p).values())<=1:
        L,path=route(p,pcbnew.In1_Cu)      # fallback: microvia in the ball, In1
    if not path: fail.append(p); print('FAIL',p.GetNumber(),p.GetNetname().split('/')[-1]); continue
    pts=simplify(path); n=p.GetNetname()
    for (x1,y1),(x2,y2) in zip(pts,pts[1:]): added[L].append((x1,y1,x2,y2,n))
    ok.append((p,L,pts)); print('ok  ',p.GetNumber(),n.split('/')[-1],b.GetLayerName(L),'side','W' if pts[-1][0]<86.8 else 'E','len %.1f'%sum(math.hypot(b2[0]-a[0],b2[1]-a[1]) for a,b2 in zip(pts,pts[1:])))
print('north set',len(north),'escaped',len(ok),'failed',len(fail))
if '--save' in sys.argv:
    for p,L,pts in ok:
        net=p.GetNet()
        for (x1,y1),(x2,y2) in zip(pts,pts[1:]):
            t=pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(MM(x1),MM(y1))); t.SetEnd(pcbnew.VECTOR2I(MM(x2),MM(y2))); t.SetLayer(L); t.SetWidth(MM(0.09)); t.SetNet(net); b.Add(t)
        if L==pcbnew.In1_Cu:
            q=p.GetPosition(); v=pcbnew.PCB_VIA(b); v.SetViaType(pcbnew.VIATYPE_MICROVIA); v.SetLayerPair(pcbnew.F_Cu,pcbnew.In1_Cu); v.SetPosition(q); v.SetWidth(pcbnew.F_Cu,MM(0.25)); v.SetDrill(MM(0.1)); v.SetNet(net); b.Add(v)
    b.Save(fn); print('saved')
