"""setup.py IN OUT ORDER_SEED : diodes of a pair stand next to each other (positions exchanged among equal parts), old wires of the 32 nets off, C-U pieces kept locked"""
import sys,math,json,random,itertools,pcbnew
b=pcbnew.LoadBoard(sys.argv[1]); mm=pcbnew.ToMM; P={f.GetReference():f for f in b.GetFootprints()}; KEEP=[]
pad=lambda r,n:next(p for p in P[r].Pads() if p.GetNumber()==n); q=lambda r,n:(mm(pad(r,n).GetPosition().x),mm(pad(r,n).GetPosition().y))
rnd=random.Random(int(sys.argv[3])); man=lambda a,c:abs(a[0]-c[0])+abs(a[1]-c[1])
SL={4:[((51.1,36.46),(51.1,39.47)),((48.65,36.46),(48.65,39.47)),((56.1,36.86),(56.1,40.06)),((53.55,36.46),(53.55,39.47)),((45.45,31.13),(47.9,31.13)),((50.35,31.13),(52.8,31.13)),((48.65,42.48),(51.1,42.48)),((55.25,31.13),(53.55,42.48))],
    5:[((126.2,36.46),(126.2,39.47)),((123.75,36.46),(123.75,39.47)),((121.3,36.46),(121.3,39.47)),((128.65,36.86),(128.65,40.06)),((117.2,31.09),(119.65,31.09)),((124.55,31.09),(127.0,31.09)),((123.75,42.48),(126.2,42.48)),((122.1,31.09),(121.3,42.48)),((112.485,43.35),(113.715,43.35))]}
EXTRA={(112.5,43.35):(pcbnew.VECTOR2I_MM(111.6,43.35),0.0),(113.7,43.35):(pcbnew.VECTOR2I_MM(114.6,43.35),180.0)} if '--spot' in sys.argv else {}
PLAN=[]; tot0=tot1=0
for a in (4,5):
    slots={}
    for k in range(16):
        r=f'D{a}{10+k}'; slots[tuple(round(v,1) for v in q(r,'3'))]=(P[r].GetPosition(),P[r].GetOrientationDegrees())
    if a==5: slots.update(EXTRA)
    if a==5 and not EXTRA: SL[5]=SL[5][:8]
    def slot(s): return min(slots,key=lambda z:math.dist(z,s))
    M={}; W={}
    for k in range(8):
        r1,r2,c=f'R{a}{14+6*k}',f'R{a}{15+6*k}',f'C{a}{11+3*k}'; pn=pad(r1,'2').GetNetname(); cp,cn=('1','2') if pad(c,'1').GetNetname()==pn else ('2','1')
        d1,d2=(f'D{a}{10+2*k}',f'D{a}{11+2*k}'); assert pad(d1,'3').GetNetname()==pn
        tot0+=man(q(r1,'2'),q(d1,'3'))+man(q(d1,'3'),q(c,cp))+man(q(r2,'2'),q(d2,'3'))+man(q(d2,'3'),q(c,cn))
        for s in range(len(SL[a])):
            o=[]
            for x,y in (SL[a][s],SL[a][s][::-1]): o.append((man(q(r1,'2'),x)+man(x,q(c,cp))+man(q(r2,'2'),y)+man(y,q(c,cn))+2*man(x,y),x,y))
            o=min(o); M[k,s]=o[0]*rnd.uniform(1,1+.12*(int(sys.argv[3])>0)); W[k,s]=o
        PLAN.append([a,k,r1,r2,d1,d2,c,cp,cn])
    i=range(8); j=min(itertools.permutations(range(len(SL[a])),8),key=lambda z:sum(M[k,z[k]] for k in range(8)))
    for k,s in zip(i,j):
        _,x,y=W[k,s]; tot1+=_
        for d,z in ((f'D{a}{10+2*k}',x),(f'D{a}{11+2*k}',y)): p,o=slots[slot(z)]; PLAN.append(('mv',d,p.x,p.y,o))
for z in [z for z in PLAN if z[0]=='mv']: P[z[1]].SetPosition(pcbnew.VECTOR2I(z[2],z[3])); P[z[1]].SetOrientationDegrees(z[4])
if EXTRA:
    gnd=b.FindNet('GND'); v18=pad('D512','2').GetNet(); BC=pcbnew.B_Cu
    def tr(net,pts,w):
        for u,v in zip(pts,pts[1:]):
            t=pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I_MM(*u)); t.SetEnd(pcbnew.VECTOR2I_MM(*v)); t.SetWidth(int(w*1e6)); t.SetLayer(BC); t.SetNet(net); b.Add(t); KEEP.append(t)
    A,B_=[next(r for r in P if r[:2]=='D5' and abs(mm(P[r].GetPosition().x)-x)<.05 and abs(mm(P[r].GetPosition().y)-43.35)<.05) for x in (111.6,114.6)]
    g1,k1,g2,k2=q(A,'1'),q(A,'2'),q(B_,'1'),q(B_,'2'); print('spot',A,B_)
    tr(v18,[(110.2,41.91),(110.2,k1[1]),k1,(111.6,k1[1]),(111.6,k2[1]),k2],.2); tr(gnd,[g1,(110.33,g1[1]),(110.33,44.7)],.2)
    t=pcbnew.PCB_VIA(b); t.SetPosition(pcbnew.VECTOR2I_MM(*g2)); t.SetDrill(300000); t.SetWidth(400000); t.SetNet(gnd); b.Add(t); KEEP.append(t)
print('length by the straight way before %.0f, after (with distance between the diodes twice) %.0f'%(tot0,tot1))
new=[]; nets=set(); mates=[]
for z in PLAN:
    if z[0]=='mv': continue
    a,k,r1,r2,d1,d2,c,cp,cn=z; u=f'U{a}01'; m=[]
    for r,d,n in ((r1,d1,cp),(r2,d2,cn)):
        net=pad(r,'2').GetNetname(); nets.add(net); assert pad(c,n).GetNetname()==net==pad(d,'3').GetNetname(); sh=net.split('/')[-1]; new+=[f'{sh}={r}.2-{d}.3',f'{sh}={d}.3-{c}.{n}']; m.append(net)
    mates.append(m)
n=0
Cp={}; 
for z in PLAN:
    if z[0]=='mv': continue
    a,c=z[0],z[6]
    for p in P[c].Pads(): Cp[p.GetNetname()]=(p,next(x for x in P[f'U{a}01'].Pads() if x.GetNetname()==p.GetNetname()))
T={}
for t in b.GetTracks():
    if t.GetNetname() in nets: T.setdefault(t.GetNetname(),[]).append(t)
bad=[]
for net,ts in T.items():
    pc,pu=Cp[net]; inn=lambda p,t,v:p.HitTest(v)
    # shortest chain of the old copper from the capacitor to the converter pin
    N={}; E=[]
    def key(l,v): return (l,round(mm(v.x),2),round(mm(v.y),2))
    import heapq
    G={}
    def add(x,y,w,t): G.setdefault(x,[]).append((y,w,t)); G.setdefault(y,[]).append((x,w,t))
    for t in ts:
        if t.Type()==pcbnew.PCB_VIA_T:
            L=[l for l in range(pcbnew.PCB_LAYER_ID_COUNT) if t.IsOnLayer(l) and pcbnew.IsCopperLayer(l)]
            for l in L[1:]: add(key(L[0],t.GetPosition()),key(l,t.GetPosition()),.1,t)
        else: add(key(t.GetLayer(),t.GetStart()),key(t.GetLayer(),t.GetEnd()),mm(t.GetLength()),t)
    for x in list(G):
        v=pcbnew.VECTOR2I_MM(x[1],x[2])
        for p,nm in ((pc,'C'),(pu,'U')):
            if p.IsOnLayer(x[0]) and p.HitTest(v): add((nm,),x,.01,None)
        for y in list(G):
            if len(y)==3 and len(x)==3 and y[0]==x[0] and y!=x and math.dist(x[1:],y[1:])<.06: add(x,y,.02,None)
    D={('C',):0}; B={}; h=[(0,('C',))]
    while h:
        d,x=heapq.heappop(h)
        if d>D[x]: continue
        for y,w,t in G.get(x,[]):
            if d+w<D.get(y,1e9): D[y]=d+w; B[y]=(x,t); heapq.heappush(h,(d+w,y))
    keep=set(); x=('U',)
    if x not in D or D[x]>4: bad.append((net,D.get(x)))
    while x in B:
        x,t=B[x]
        if t is not None: keep.add(t.m_Uuid.AsString())
    for t in ts:
        if t.m_Uuid.AsString() in keep: t.SetLocked(True)
        else: b.Remove(t); KEEP.append(t); n+=1
print('removed',n,'odd',bad)
for z in list(b.Zones()):
    if z.IsTeardropArea() and z.GetNetname() in nets: b.Remove(z); KEEP.append(z)
b.Save(sys.argv[2]); json.dump(dict(new=','.join(new),mates=mates),open(sys.argv[2]+'.pair','w'))
