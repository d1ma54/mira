"""split.py BOARD DUMP WIDE WRES OUT : bands -> two wires 0.3 mm apart, as a start for the single wires; the rest as the band run left it"""
import sys,json,math,pcbnew
B,D,Wd,R,OUT=sys.argv[1:6]; b=pcbnew.LoadBoard(B); mm=pcbnew.ToMM; mp=json.load(open(Wd+'.map')); M=json.load(open(B+'.pair')); J=json.load(open(D+'.json'))['units']
pad={}
for f in b.GetFootprints():
    for p in f.Pads(): pad[f.GetReference()+'.'+p.GetNumber()]=((mm(p.GetPosition().x),mm(p.GetPosition().y)),0 if p.IsOnLayer(pcbnew.F_Cu) else 4)
res=[l.split() for l in open(R)]; old=[l.split() for l in open(D) if l.startswith('N ')]; new=list(map(int,open(D+'.new').read().split()))
path=lambda r:[(int(r[3+3*i]),float(r[4+3*i]),float(r[5+3*i])) for i in range(int(r[2]))]
out={}
for i,k in enumerate(mp['keep']): out[k]=(int(res[i][1]),path(res[i]))
seg={}
for z in M['new'].split(','):
    n,q=z.rsplit('=',1); seg.setdefault(n,[]).append(q.split('-'))
at={}
for i in new: at.setdefault(J[i]['net'],[]).append(i)
def halves(p,s):
    """wire on side s (+1 left, -1 right) of the band's middle line"""
    q=[p[0]]
    for a in p[1:]:
        if a[0]==q[-1][0] and math.dist(a[1:],q[-1][1:])<1e-6: continue
        q.append(a)
    dirs=[]
    for a,c in zip(q,q[1:]):
        L=math.dist(a[1:],c[1:]); dirs.append(None if a[0]!=c[0] else ((c[1]-a[1])/L,(c[2]-a[2])/L))
    nrm=lambda d:(-d[1]*s,d[0]*s); o=[]
    for i,a in enumerate(q):
        dn=dirs[i] if i<len(dirs) else None; dp=dirs[i-1] if i else None; here=(a[1],a[2])
        via=(i<len(dirs) and dirs[i] is None) or (i and dirs[i-1] is None)
        if via:
            j=i if (i<len(dirs) and dirs[i] is None) else i-1          # via between j and j+1
            d1=dirs[j-1] if j else None; d2=dirs[j+1] if j+1<len(dirs) else None; d1=d1 or d2 or (0,1); d2=d2 or d1; la,lb=sorted((q[j][0],q[j+1][0])); k=.225 if (la,lb) in ((0,1),(3,4)) else .3
            n1,n2=nrm(d1),nrm(d2); v=n1 if abs(n1[0]-n2[0])+abs(n1[1]-n2[1])<1e-6 else (n1[0]+n2[0],n1[1]+n2[1]); w=(here[0]+k*v[0],here[1]+k*v[1])
            if i==j:
                n=n1; e=(here[0]+.15*n1[0]-d1[0]*.3,here[1]+.15*n1[1]-d1[1]*.3)
                if dirs[j-1:j] and dirs[j-1]: o.append((a[0],*e))
                o.append((a[0],*w))
            else:
                o.append((a[0],*w))
                if j+1<len(dirs): o.append((a[0],here[0]+.15*n2[0]+d2[0]*.3,here[1]+.15*n2[1]+d2[1]*.3))
        elif dp and dn:
            n1,n2=nrm(dp),nrm(dn); den=1+n1[0]*n2[0]+n1[1]*n2[1]; f=.15/max(den,.3); o.append((a[0],here[0]+f*(n1[0]+n2[0]),here[1]+f*(n1[1]+n2[1])))
        else:
            n=nrm(dn or dp); o.append((a[0],here[0]+.15*n[0],here[1]+.15*n[1]))
    return o
S=0
for w,(k,(p,n)) in zip(mp['W'],[(k,v) for k,v in enumerate(mp['V']) for _ in (0,1)]):
    part=(w-mp['W'][0])%2; ip,inn=at[p][part],at[n][part]
    if res[w][1]=='0' or f'unit {w}\n' in open(R+'.log').read(): 
        for i in (ip,inn): out[i]=(0,path([0,0,old[i][10]]+old[i][11:]))
        continue
    mid=path(res[w]); ends=lambda net:[pad[z] for z in seg[net.split('/')[-1]][part]]; E=[ends(p),ends(n)]; best=None
    for s in (1,-1):
        h=[halves(mid,s),halves(mid,-s)]; c=sum(math.dist(h[i][0][1:],E[i][0][0])+math.dist(h[i][-1][1:],E[i][1][0]) for i in (0,1))
        if best is None or c<best[0]: best=(c,h)
    for i,h,e in ((ip,best[1][0],E[0]),(inn,best[1][1],E[1])):
        q=[(e[0][1],*e[0][0])]
        q.append((q[0][0],h[0][1],h[0][2])); q+=h; q.append((e[1][1],h[-1][1],h[-1][2])); q.append((e[1][1],*e[1][0]))
        z=[q[0]]
        for a in q[1:]:
            if a[0]==z[-1][0] and math.dist(a[1:],z[-1][1:])<1e-6: continue
            z.append(a)
        out[i]=(1,z); S+=1
with open(OUT,'w') as f:
    for i in range(len(J)): c,q=out[i]; print(i,c,len(q),*(v for z in q for v in z),file=f)
print('wires from bands',S,'of',len(new))
