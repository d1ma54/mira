"""wide.py BOARD DUMP OUT : the 64 single pieces of the pairs become 32 pieces of one 0.4 mm band"""
import sys,json,pcbnew,math
B,D,OUT=sys.argv[1:4]; b=pcbnew.LoadBoard(B); mm=pcbnew.ToMM; M=json.load(open(B+'.pair')); J=json.load(open(D+'.json')); NET={v:int(k) for k,v in J['nets'].items()}
pad={}; 
for f in b.GetFootprints():
    for p in f.Pads(): pad[f.GetReference()+'.'+p.GetNumber()]=(mm(p.GetPosition().x),mm(p.GetPosition().y))
vid={}; V=[]
for k,(p,n) in enumerate(M['mates']): vid[NET[p]]=vid[NET[n]]=9000+k; V.append((p,n))
seg={}
for z in M['new'].split(','):
    n,q=z.rsplit('=',1); seg.setdefault(n,[]).append(q.split('-'))
L=open(D).read().splitlines(); out=[]; units=[]; i=-1; cen={'U401':(64.2,37.5),'U501':(109.5,37.5)}
newset=set(map(int,open(D+'.new').read().split())); keep=[]
for l in L:
    z=l.split()
    if z[0]=='N':
        i+=1
        if i in newset: continue
        keep.append(i); units.append(l); continue
    if z[0] in 'CRZ' and int(z[2]) in vid: z[2]=str(vid[int(z[2])]); l=' '.join(z)
    out.append(l)
W=[]
for k,(p,n) in enumerate(V):
    sp,sn=seg[p.split('/')[-1]],seg[n.split('/')[-1]]
    mid=lambda a,c:((pad[a][0]+pad[c][0])/2,(pad[a][1]+pad[c][1])/2)
    r=mid(sp[0][0],sn[0][0]); r=(r[0],46.6); d=mid(sp[0][1],sn[0][1]); c=mid(sp[1][1],sn[1][1]); u=cen['U401' if sp[0][0][1]=='4' else 'U501']
    a,e=pad[sp[1][1]],pad[sn[1][1]]
    if abs(a[1]-e[1])<.01: c=(c[0],c[1]+math.copysign(.9,c[1]-u[1]))
    else: c=(c[0]+math.copysign(.9,c[0]-u[0]),c[1])
    for x,y in ((r,d),(d,c)):
        x,y=[tuple(round(q/.05)*.05 for q in w) for w in (x,y)]
        units.append(f'N {9000+k} 0.4 0 {x[0]:.4f} {x[1]:.4f} 31 {y[0]:.4f} {y[1]:.4f} 31 3 1 {x[0]:.4f} {x[1]:.4f} 1 {x[0]:.4f} {y[1]:.4f} 1 {y[0]:.4f} {y[1]:.4f} 0'); W.append(len(units)-1)
open(OUT,'w').write('\n'.join(out+units)+'\n'); open(OUT+'.new','w').write(' '.join(map(str,W))); open(OUT+'.mates','w').write('')
fz=set(map(int,open(D+'.frz').read().split())); open(OUT+'.frz','w').write(' '.join(str(a) for a,c in enumerate(keep) if c in fz)); json.dump(dict(keep=keep,W=W,V=V),open(OUT+'.map','w')); print(len(units),'units',len(W),'bands')
