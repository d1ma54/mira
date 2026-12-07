import sys; sys.path.insert(0,'tools/upper')
import pcbnew, itertools
from gridroute import *
b=pcbnew.LoadBoard(sys.argv[1]); it=Items(b)
F,I1,I6,B=pcbnew.F_Cu,pcbnew.In1_Cu,pcbnew.In6_Cu,pcbnew.B_Cu
L=[(81.2,45.3,I1,'U403A-+'),(83.5,44.95,I6,'D422'),(96.61,44.6,I6,'U503B-+'),(99.5,44.6,I6,'D510'),(101.05,44.6,I6,'D511')]
TR=it.tr; VI=it.vi
def test(x,ye,lay,net,rip,south=2.0,pads=()):
    it.tr=[a for a in TR if not (a[6] in rip and min(a[1],a[3])<ye+south+0.5 and not(abs(a[0]-a[2])<0.01 and max(a[1],a[3])>47))]
    it.vi=[v for v in VI if v[5] not in rip]
    pd=it.pd
    if pads: it.pd=[q for q in pd if q[5] not in pads]
    outer=F if lay==I1 else B
    W=Win(x-4,ye-3.2,x+4,ye+south,x,ye)
    T,_,Mi=masks(it,W,net,[lay,outer],micro=[(outer,lay)],via=False)
    r=astar(W,[T[lay],T[outer]],(0,)+W.ij(x,ye),lambda li,jx,jy,g:0.0 if W.Y[jy]<ye-2.5 else None,layers=2,micro=Mi[(outer,lay)],d0=6)
    it.pd=pd
    return r
for x,ye,lay,key in L:
    net=[a[6] for a in TR if key in a[6]][0]
    near=sorted({a[6] for a in TR if a[6]!=net and abs((a[0]+a[2])/2-x)<4 and ye-3.3<min(a[1],a[3])<ye+2.2}|{v[5] for v in VI if v[5]!=net and abs(v[0]-x)<4 and ye-3.3<v[1]<ye+2.2})
    print('lane %.2f %s: %d nets near'%(x,key,len(near)))
    one=[n for n in near if test(x,ye,lay,net,{n})]
    print('   opens with ONE net removed:',[n.split('/')[-1] for n in one])
    if not one:
        two=[(m,n) for m,n in itertools.combinations(near,2) if test(x,ye,lay,net,{m,n})]
        print('   opens with TWO removed:',[(m.split('/')[-1],n.split('/')[-1]) for m,n in two][:12])
