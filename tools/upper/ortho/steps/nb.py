import sys,math,pcbnew,collections
b=pcbnew.LoadBoard(sys.argv[1]); C=collections.defaultdict(list)
def pts(t,st=.1):
    a,c=t.GetStart(),t.GetEnd()
    if t.Type()==pcbnew.PCB_ARC_T:
        o=t.GetCenter(); r=math.dist((a.x,a.y),(o.x,o.y)); A=math.atan2(a.y-o.y,a.x-o.x); D=t.GetAngle().AsRadians(); n=max(1,int(abs(D)*r/1e6/st)); return [((o.x+r*math.cos(A+D*(i+.5)/n))/1e6,(o.y+r*math.sin(A+D*(i+.5)/n))/1e6) for i in range(n)],abs(D)*r/1e6/n
    L=math.dist((a.x,a.y),(c.x,c.y))/1e6; n=max(1,int(L/st)); return [((a.x+(c.x-a.x)*(i+.5)/n)/1e6,(a.y+(c.y-a.y)*(i+.5)/n)/1e6) for i in range(n)],L/n
G=collections.defaultdict(list)
for t in b.GetTracks():
    if t.Type()==pcbnew.PCB_VIA_T: continue
    P,s=pts(t); n=t.GetNetname().split('/')[-1]; w=t.GetWidth()/2e6
    for p in P: G[t.GetLayer(),int(p[0]),int(p[1])].append((p,n,w)); C[n].append((t.GetLayer(),p,w,s))
def pair(n): return n[:-2] if n[-2:] in('_P','_N') else n
for N in sys.argv[2:]:
    R=collections.defaultdict(lambda:[0,0,9])
    for l,p,w,s in C[N]:
        best={}
        for i in(-1,0,1):
            for j in(-1,0,1):
                for q,m,v in G.get((l,int(p[0])+i,int(p[1])+j),()):
                    if pair(m)==pair(N): continue
                    d=math.dist(p,q)-w-v
                    if d<best.get(m,9): best[m]=d
        for m,d in best.items():
            if d<.35: R[m][0]+=s
            if d<.225: R[m][1]+=s
            R[m][2]=min(R[m][2],d)
    print(N,[(m,'<.35',round(a,1),'<=.22',round(c,1),'min',round(d,2)) for m,(a,c,d) in sorted(R.items(),key=lambda x:-x[1][0])[:4] if a>.5])
