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
POWERNETS={'Net-(C210-Pad1)'}   # filtered FPGA supply after FB201: a power ball, via in the pad
def used(n): return n and not n.startswith('unconnected') and n!='GND' and not n.startswith('+') and 'VCC' not in n and n not in POWERNETS
north=[p for p in pads if used(p.GetNetname()) and ring(p)['N']<=min(ring(p)['W'],ring(p)['E'],ring(p)['S'])]
if '--nwe' in sys.argv:   # north, west and east sides together (south goes down into the lane ends, separate)
    north=[p for p in pads if used(p.GetNetname()) and min(ring(p)['N'],ring(p)['W'],ring(p)['E'])<=ring(p)['S']]
# reserved items
LAYS=[pcbnew.F_Cu,pcbnew.In1_Cu,pcbnew.In4_Cu,pcbnew.In6_Cu]
VIALAYS=LAYS+[pcbnew.B_Cu]   # a through via also meets the back side (parts under the FPGA)
HOLE=0.15   # via hole radius; hole to foreign copper 0.2 (board setup)
res={L:[] for L in VIALAYS}
VR=0.225   # through via 0.45/0.3
for p in pads:
    x,y=mm(p.GetPosition().x),mm(p.GetPosition().y); r=min(ring(p).values()); n=p.GetNetname()
    if r>=2 and used(n): res[pcbnew.In1_Cu].append((x,y,0.125,n))
    if r>=2 and (n=='GND' or n.startswith('+') or 'VCC' in n or n in POWERNETS):
        for L in VIALAYS: res[L].append((x,y,VR,n))
X0,X1,Y0,Y1,ST=77.0,96.6,30.0,45.0+SHIFT,0.05
NX,NY=int((X1-X0)/ST)+1,int((Y1-Y0)/ST)+1
def inside(x,y): return BX0<=x<=BX1 and BY0<=y<=BY1
added={L:[] for L in VIALAYS}
vias=[]   # dog-bone vias (x,y,net)   # (x1,y1,x2,y2,net) of probe tracks
def segd(px,py,x1,y1,x2,y2):
    dx,dy=x2-x1,y2-y1; L=dx*dx+dy*dy; t=0 if L==0 else max(0,min(1,((px-x1)*dx+(py-y1)*dy)/L)); return math.hypot(px-x1-t*dx,py-y1-t*dy)
base_cache={}
def blocked(i,j,L,net):
    x,y=X0+i*ST,Y0+j*ST
    if y<EDGE+0.25+0.045: return True
    cl=(0.1 if inside(x,y) else 0.2)+0.02; need=0.045+cl
    k=(i,j,L,net)
    if k not in base_cache:
        bl=[q for q in G.block(x,y,net,need,[L])]
        r=any(math.hypot(x-rx,y-ry)<(max(rr+need,HOLE+0.2+0.065) if rr>=VR else rr+need) for rx,ry,rr,rn in res[L] if rn!=net)
        base_cache[k]=bool(bl) or r
    if base_cache[k]: return True
    if any(math.hypot(x-vx,y-vy)<max(VR+need,HOLE+0.2+0.045+0.02) for vx,vy,vn in vias if vn!=net): return True
    return any(segd(x,y,*s[:4])<0.045+0.045+cl for s in added[L] if s[4]!=net)
def route(p,force=None,start=None):
    n=p.GetNetname(); x,y=mm(p.GetPosition().x),mm(p.GetPosition().y); rg=min(ring(p).values())
    L=force or (pcbnew.F_Cu if rg<=1 else pcbnew.In1_Cu)
    if start: x,y=start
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
def via_ok(vx,vy,n):
    for L in VIALAYS:
        if G.block(vx,vy,n,max(VR+0.12,HOLE+0.2+0.02),[L]): return False
        if any(math.hypot(vx-rx,vy-ry)<VR+rr+0.12 for rx,ry,rr,rn in res[L] if rn!=n): return False
        if any(segd(vx,vy,*q[:4])<max(VR+0.045+0.12,HOLE+0.2+0.065) for q in added[L] if q[4]!=n): return False
    return not any(math.hypot(vx-a,vy-c)<2*VR+0.1 for a,c,_ in vias)
def dogbone(p):
    n=p.GetNetname(); x,y=mm(p.GetPosition().x),mm(p.GetPosition().y)
    for dx,dy in sorted(((-0.4,-0.4),(0.4,-0.4),(-0.4,0.4),(0.4,0.4)),key=lambda d:(d[1],abs((x+d[0])-86.83)*-1)):
        vx,vy=x+dx,y+dy
        if not via_ok(vx,vy,n): continue
        if any(segd(qx,qy,x,y,vx,vy)<0.045+0.1+rr for qx,qy,rr in [(mm(q.GetPosition().x),mm(q.GetPosition().y),0.16) for q in pads if q.GetNetname()!=n and math.hypot(mm(q.GetPosition().x)-x,mm(q.GetPosition().y)-y)<1.2]): continue
        if any(segd(x,y,*q[:4])<0.09+0.1 or segd(vx,vy,*q[:4])<0.09+0.1 for q in added[pcbnew.F_Cu] if q[4]!=n): continue
        vias.append((vx,vy,n))
        for L2 in (pcbnew.In4_Cu,pcbnew.In6_Cu):
            L,path=route(p,L2,(vx,vy))
            if path:
                added[pcbnew.F_Cu].append((x,y,vx,vy,n)); return [(x,y)]+path,L
        vias.pop()
    return None,None
order=sorted(north,key=lambda p:(min(ring(p).values()),min(ring(p)['W'],ring(p)['E'])))
ok=[];fail=[]
DB=int(next((a.split('=')[1] for a in sys.argv if a.startswith('--dbring=')),'99'))
CXP,CYP=(XS[0]+XS[-1])/2,(YS[0]+YS[-1])/2
DBN=int(next((a.split('=')[1] for a in sys.argv if a.startswith('--dbnorth=')),'99'))
pre=[p for p in order if min(ring(p).values())>=DB or (ring(p)['N']==min(ring(p).values()) and ring(p)['N']>=DBN)]
for p in pre:   # deep rings first: dog-bone towards the package centre, escape on In4 / In6
    n=p.GetNetname(); x,y=mm(p.GetPosition().x),mm(p.GetPosition().y)
    sx=0.4 if x<CXP else -0.4; sy=0.4 if y<CYP else -0.4
    done=False
    for dx,dy in ((sx,sy),(sx,-sy),(-sx,sy)):
        vx,vy=x+dx,y+dy
        if not via_ok(vx,vy,n): continue
        vias.append((vx,vy,n))
        for L2 in (pcbnew.In4_Cu,pcbnew.In6_Cu):
            L,path=route(p,L2,(vx,vy))
            if path:
                added[pcbnew.F_Cu].append((x,y,vx,vy,n)); pts=simplify(path)
                for (x1,y1),(x2,y2) in zip(pts,pts[1:]): added[L].append((x1,y1,x2,y2,n))
                ok.append((p,L,[(x,y)]+pts)); print('via ',p.GetNumber(),n.split('/')[-1],b.GetLayerName(L)); done=True; break
        if done: break
        vias.pop()
    if not done: fail.append(p); print('FAIL',p.GetNumber(),n.split('/')[-1],'(dog-bone)')
order=[p for p in order if p not in pre]
for p in order:
    L,path=route(p)
    if not path and min(ring(p).values())<=1:
        L,path=route(p,pcbnew.In1_Cu)      # fallback: microvia in the ball, In1
    if not path and '--dogbone' in sys.argv:
        path,L=dogbone(p)
    if not path: fail.append(p); print('FAIL',p.GetNumber(),p.GetNetname().split('/')[-1]); continue
    pts=simplify(path); n=p.GetNetname()
    for (x1,y1),(x2,y2) in zip(pts,pts[1:]): added[L].append((x1,y1,x2,y2,n))
    ok.append((p,L,pts)); print('ok  ' if not (vias and vias[-1][2]==n and L in (pcbnew.In4_Cu,pcbnew.In6_Cu)) else 'via ',p.GetNumber(),n.split('/')[-1],b.GetLayerName(L),'side','W' if pts[-1][0]<86.8 else 'E','len %.1f'%sum(math.hypot(b2[0]-a[0],b2[1]-a[1]) for a,b2 in zip(pts,pts[1:])))
print('north set',len(north),'escaped',len(ok),'failed',len(fail),'dog-bone vias',len(vias))
if '--save' in sys.argv:
    def T(x1,y1,x2,y2,L,net):
        t=pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(MM(x1),MM(y1))); t.SetEnd(pcbnew.VECTOR2I(MM(x2),MM(y2))); t.SetLayer(L); t.SetWidth(MM(0.09)); t.SetNet(net); b.Add(t)
    def V(x,y,net,through):
        v=pcbnew.PCB_VIA(b)
        if through: v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(pcbnew.F_Cu,pcbnew.B_Cu); v.SetWidth(pcbnew.F_Cu,MM(0.45)); v.SetDrill(MM(0.3))
        else: v.SetViaType(pcbnew.VIATYPE_MICROVIA); v.SetLayerPair(pcbnew.F_Cu,pcbnew.In1_Cu); v.SetWidth(pcbnew.F_Cu,MM(0.25)); v.SetDrill(MM(0.1))
        v.SetPosition(pcbnew.VECTOR2I(MM(x),MM(y))); v.SetNet(net); b.Add(v)
    for p,L,pts in ok:
        net=p.GetNet()
        if L in (pcbnew.In4_Cu,pcbnew.In6_Cu):     # dog-bone: F stub ball -> via, then the inner layer
            (x0,y0),(vx,vy)=pts[0],pts[1]; T(x0,y0,vx,vy,pcbnew.F_Cu,net); V(vx,vy,net,True); pts=pts[1:]
        elif L==pcbnew.In1_Cu: V(pts[0][0],pts[0][1],net,False)
        for (x1,y1),(x2,y2) in zip(pts,pts[1:]): T(x1,y1,x2,y2,L,net)
    b.Save(fn); print('saved')
