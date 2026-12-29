"""gfar.py BOARD : ground way over copper of every capacitor to its nearest ground via, longest first. Under U401/U501 the way runs over the middle of the pad under the chip, so it looks longer than it is"""
import sys
import os; s=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'feed.py')).read().split("G={}")[0]; exec(s)
gnd=[n for n in pads if sh(n)=='GND'][0]; P,L,T,E,pn=graph(gnd); R=[]
for k,i in pn.items():
    if not re.match(r'C\d',k): continue
    D,pr=dij(E,i); v=min(((x,j) for j,x in D.items() if T[j] and T[j][0]=='via' and T[j][1]>.15),default=(99,None))
    R.append((round(v[0],1),k,b.FindFootprintByReference(k.split('.')[0]).GetValue(),v[1] and tuple(round(z,2) for z in P[v[1]])))
R.sort(key=lambda r:-r[0]); [print(*r) for r in R if r[0]>2.6]
