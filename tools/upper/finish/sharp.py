# sharp.py BOARD : joints of exactly two tracks of one net, away from its pads and vias, that turn by 80 degrees or more
import pcbnew,sys,math,collections as C
b=pcbnew.LoadBoard(sys.argv[1]); J=C.defaultdict(list); V=C.defaultdict(list); T=C.defaultdict(list); P=C.defaultdict(list)
for t in b.GetTracks():
    n=t.GetNetname()
    if t.GetClass()=='PCB_VIA': V[n].append(t); continue
    T[n,t.GetLayer()].append(t); s,e=t.GetStart(),t.GetEnd()
    if t.GetClass()=='PCB_ARC':
        c=t.GetCenter(); m=t.GetMid(); cr=(s.x-c.x)*(m.y-c.y)-(s.y-c.y)*(m.x-c.x); k=1 if cr>0 else -1
        ds=(-(s.y-c.y)*k,(s.x-c.x)*k); de=((e.y-c.y)*k,-(e.x-c.x)*k)
    else: ds=(e.x-s.x,e.y-s.y); de=(-ds[0],-ds[1])
    if math.hypot(*ds)==0: continue
    for p,d in ((s,ds),(e,de)): J[n,t.GetLayer(),round(p.x/2000),round(p.y/2000)].append((d,p,t))
for q in b.GetFootprints():
    for p in q.Pads(): P[p.GetNetname()].append(p)
N=0
for (n,l,_,_),v in sorted(J.items(),key=lambda z:z[0]):
    if len(v)!=2: continue
    (a,p,t),(c,_,u)=v; g=180-math.degrees(math.acos(max(-1,min(1,(a[0]*c[0]+a[1]*c[1])/math.hypot(*a)/math.hypot(*c)))))
    if g<80 or any(w.IsOnLayer(l) and w.HitTest(p) for w in V[n]+P[n]) or any(w not in (t,u) and w.HitTest(p) and math.dist((w.GetStart().x,w.GetStart().y),(p.x,p.y))>3000 and math.dist((w.GetEnd().x,w.GetEnd().y),(p.x,p.y))>3000 for w in T[n,l]): continue
    N+=1; print('%-34s %-7s %.3f %.3f turn %d  len %.2f %.2f w %.2f'%(n.split('/')[-1],b.GetLayerName(l),p.x/1e6,p.y/1e6,g,t.GetLength()/1e6,u.GetLength()/1e6,t.GetWidth()/1e6))
print('sharp',N)
