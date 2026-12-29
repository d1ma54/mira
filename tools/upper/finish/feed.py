"""feed.py BOARD : every supply pin of every IC on the supply nets: copper way to its nearest capacitor and to its nearest through via, ground way of that capacitor to a via, and whether the way from the via to the pin runs through a capacitor pad"""
import pcbnew,sys,math,collections,heapq,re
class KT:
    def __init__(s,A):
        s.A=A; s.g=collections.defaultdict(list); [s.g[(int(x//.2),int(y//.2))].append(i) for i,(x,y) in enumerate(A)]
    def query_ball_point(s,q,r):
        k=int(r//.2)+1; a,c=int(q[0]//.2),int(q[1]//.2)
        return [i for u in range(a-k,a+k+1) for v in range(c-k,c+k+1) for i in s.g.get((u,v),()) if math.dist(s.A[i],q)<=r]
    def query_pairs(s,r):
        return [(i,j) for i,q in enumerate(s.A) for j in s.query_ball_point(q,r) if i<j]
b=pcbnew.LoadBoard(sys.argv[1]); m=lambda v:v/1e6; sh=lambda n:n.split('/')[-1]; VT=pcbnew.PCB_VIA_T
NETS={'+18V','-18V','+15V','-15V','+5V','+3V3','+3.3VA','+3V3A','+2V8','+2V5','+1V8','+1V1','AVCC_A','AVCC_B'}
sup={p.GetNetname() for p in b.GetPads() if re.fullmatch(r'[+-]\d+(V\d*|\.\d+V)A?',sh(p.GetNetname())) or sh(p.GetNetname()) in NETS or re.match(r'AVCC|AVDD|VREG',sh(p.GetNetname()))}
seedrefs={'FB%d'%i for i in (101,102,103,104,201,301,302,401,402,501,502)}
sup|={p.GetNetname() for f in b.GetFootprints() if f.GetReference() in seedrefs for p in f.Pads() if p.GetNetname()}
tr=collections.defaultdict(list); [tr[t.GetNetname()].append(t) for t in b.GetTracks()]
pads=collections.defaultdict(list); [pads[p.GetNetname()].append(p) for p in b.GetPads() if p.GetNetname()]
CU=list(b.GetEnabledLayers().CuStack()); name=lambda p:p.GetParentFootprint().GetReference()+'.'+p.GetNumber()
def graph(net):
    P=[];L=[];tag=[];E=collections.defaultdict(list)
    def add(x,y,l,t=None): P.append((x,y));L.append(l);tag.append(t);return len(P)-1
    def link(i,j,d=None):
        d=math.dist(P[i],P[j]) if d is None else d; E[i].append((j,d));E[j].append((i,d))
    for t in tr[net]:
        if t.Type()==VT:
            q=t.GetPosition(); ids=[add(m(q.x),m(q.y),l,('via',t.GetDrillValue()/1e6)) for l in CU if t.IsOnLayer(l)]
            for i in ids[1:]: link(ids[0],i,.1)
        else:
            n=max(1,int(m(t.GetLength())/.08)); s,e=t.GetStart(),t.GetEnd(); prev=None
            if t.Type()==pcbnew.PCB_ARC_T:
                c=t.GetCenter(); r=t.GetRadius(); a0=math.atan2(s.y-c.y,s.x-c.x); da=math.radians(t.GetAngle().AsDegrees()); f=lambda k:(m(c.x+r*math.cos(a0+da*k/n)),m(c.y+r*math.sin(a0+da*k/n)))
            else: f=lambda k:(m(s.x+(e.x-s.x)*k/n),m(s.y+(e.y-s.y)*k/n))
            for k in range(n+1):
                i=add(*f(k),t.GetLayer()); prev is not None and link(prev,i); prev=i
    A=list(P); pn={}
    if len(P):
        kt=KT(A)
        for i,j in kt.query_pairs(.09):
            if L[i]==L[j]: link(i,j)
    n0=len(P)
    for p in pads[net]:
        q=p.GetPosition(); ids=[add(m(q.x),m(q.y),l,('via',p.GetDrillSize().x/1e6) if p.GetDrillSize().x>150000 else ('pad',name(p))) for l in CU if p.IsOnLayer(l)]
        for i in ids[1:]: link(ids[0],i,.1)
        
        if ids and (name(p) not in pn or p.GetDrillSize().x==0): pn[name(p)]=ids[0]
        r=math.hypot(p.GetBoundingBox().GetWidth(),p.GetBoundingBox().GetHeight())/2e6
        if n0:
            for i in ids:
                for j in kt.query_ball_point(P[i],r+.01):
                    if L[j]==L[i] and p.HitTest(pcbnew.VECTOR2I(int(P[j][0]*1e6),int(P[j][1]*1e6))): link(i,j)
    return P,L,tag,E,pn
def dij(E,s,block=()):
    D={s:0};h=[(0,s)];pr={}
    while h:
        d,i=heapq.heappop(h)
        if d>D[i]: continue
        for j,w in E[i]:
            if j in block: continue
            if d+w<D.get(j,1e9): D[j]=d+w;pr[j]=i;heapq.heappush(h,(d+w,j))
    return D,pr
G={}
def gr(n):
    if n not in G: G[n]=graph(n)
    return G[n]
gnd=[n for n in pads if sh(n)=='GND'][0]; gP,gL,gT,gE,gN=gr(gnd)
R=[]
for net in sorted(sup,key=sh):
    if sh(net)=='GND': continue
    P,L,T,E,pn=gr(net)
    caps={k for k in pn if re.match(r'C\d',k)}
    def gside(k):
        r,n=k.split('.'); o=r+'.'+('1' if n=='2' else '2'); return o if o in gN else None
    good={k for k in caps if gside(k)}
    # nodes covered by cap pads
    for k,i in pn.items():
        if not re.match(r'U\d',k) or i is None or k.startswith('U201.'): continue
        D,pr=dij(E,i)
        c=min(((D[pn[c]],c) for c in good if pn[c] in D),default=(None,None)); v=min(((d,j) for j,d in D.items() if T[j] and T[j][0]=='via' and T[j][1]>.2),default=(None,None))
        sl=min((math.dist(P[i],P[pn[x]]),x) for x in good) if good else (None,None)
        gv=None
        if c[1]:
            d,_=dij(gE,gN[gside(c[1])]); gv=min((x for j,x in d.items() if gT[j] and gT[j][0]=='via' and gT[j][1]>.2),default=None)
        thru=None
        if v[1] is not None:
            j=v[1]; path=[j]
            while path[-1]!=i: path.append(pr[path[-1]])
            thru=any(T[x] and T[x][0]=='pad' and T[x][1] in good for x in path)
        R.append((sh(net),k,c,sl,gv,v[0],thru))
f=lambda x:'  -  ' if x is None else '%5.2f'%x
grp=collections.OrderedDict()
for net,k,c,sl,gv,v,th in R:
    r=re.sub(r'^U(\d{3,4})\.',lambda q:('U#%s.'%q[1][-2:] if 700<=int(q[1])<2300 else 'U%s.'%q[1]),k)
    grp.setdefault((net,r),[]).append((c,sl,gv,v,th,k))
print('net pin n | cap by copper (worst) | cap by air (worst) | cap gnd->via (worst) | pin->via | via->pin through cap')
for (net,r),l in grp.items():
    w=max(l,key=lambda x:(x[0][0] is None,x[0][0] or 0)); a=max(l,key=lambda x:x[1][0] or 0); g=max((x[2] for x in l if x[2] is not None),default=None)
    fl=''
    if w[0][0] is None or w[0][0]>3: fl+=' FAR'
    if (a[1][0] or 99)>3: fl+=' AIR'
    if g is None or g>1.5: fl+=' GND'
    if any(x[4] is False and (x[0][0] or 9)>x[3]+.6 for x in l): fl+=' PAST'
    print(f'{net:8}{r:9}{len(l):3} |{f(w[0][0])} {w[0][1]} |{f(a[1][0])} {a[1][1]} |{f(g)} |{f(max((x[3] or 0) for x in l))} | {sum(x[4] is True for x in l)}/{len(l)} {fl}')
