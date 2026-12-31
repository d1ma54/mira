"""pick.py BOARD : rough pickup of each analog pair from lines that switch while the scope records (DAC bus and clocks, SPI of the precise ADCs, serial range bus excluded: idle).
Coupling per mm from the field solver: 0.052 pF straight over, 0.041 at 0.1 mm, 0.026 at 0.2 mm aside; side by side on one layer 0.02 pF at a 0.2 mm gap (estimate). Voltage = dC * 3.3 V / 150 pF, dC = difference between the two wires."""
import pcbnew,math,sys,re
from collections import defaultdict
b=pcbnew.LoadBoard(sys.argv[1]); mm=pcbnew.ToMM; VT=pcbnew.PCB_VIA_T
def smp(t):
    s,e=t.GetStart(),t.GetEnd(); L=mm(t.GetLength()); n=max(1,round(L/.05))
    if t.Type()==pcbnew.PCB_ARC_T:
        c=t.GetCenter(); r=math.hypot(s.x-c.x,s.y-c.y); a0=math.atan2(s.y-c.y,s.x-c.x); an=t.GetAngle().AsRadians(); return [(mm(c.x+r*math.cos(a0+an*(i+.5)/n)),mm(c.y+r*math.sin(a0+an*(i+.5)/n)),L/n) for i in range(n)]
    return [(mm(s.x)+(mm(e.x)-mm(s.x))*(i+.5)/n,mm(s.y)+(mm(e.y)-mm(s.y))*(i+.5)/n,L/n) for i in range(n)]
LOUD=re.compile(r'^(DAC_|P[AB]_|S[AB]_(CLK|D[PN]|DCO|FCO)|TX|RX|LINK)'); G=defaultdict(list)
P={(f.GetReference(),p.GetNumber()):p.GetNetname() for f in b.GetFootprints() for p in f.Pads()}; W={}
for a in (4,5):
    for k in range(8):
        for j in (14,15): W[P[(f'R{a}{j+6*k}','2')]]=(f'U{a}{3+k:02d}',j-14)
for t in b.GetTracks():
    n=t.GetNetname().split('/')[-1]
    if t.Type()!=VT and LOUD.search(n):
        for x,y,_ in smp(t): G[(t.GetLayerName(),int(x*2),int(y*2))].append((x,y,n))
ADJ={'F.Cu':'In1.Cu','In1.Cu':'F.Cu','In6.Cu':'B.Cu','B.Cu':'In6.Cu'}; C=defaultdict(float); LV=re.compile(r'^(S[AB]_|TX|RX|LINK)')
for t in b.GetTracks():
    if t.Type()==VT or t.GetNetname() not in W: continue
    l=t.GetLayerName(); u,h=W[t.GetNetname()]
    for x,y,d in smp(t):
        best={}
        for L,side in ((l,1),(ADJ.get(l),0)):
            for i in (-1,0,1):
                for j in (-1,0,1):
                    for q in G.get((L,int(x*2)+i,int(y*2)+j),()):
                        r=math.hypot(x-q[0],y-q[1])
                        c=(0 if r>.65 else .02*(.3/max(r,.3))**2) if side else (0 if r>.45 else .052 if r<.05 else .041 if r<.15 else .026 if r<.25 else .012)
                        if c>best.get(q[2],0): best[q[2]]=c
        for n,c in best.items(): C[u,n,h]+=c*d*(.11 if LV.search(n) else 1)
T=[]
for u in sorted({z for z,_ in W.values()}):
    r=sorted(((abs(C[u,n,0]-C[u,n,1])*3.3/150*1e3,n) for n in {k[1] for k in C if k[0]==u}),reverse=True); s=sum(z[0] for z in r if z[1].startswith('DAC_') and 'CLK' not in z[1]); T.append((r[0][0] if r else 0,s)); print(u,'worst line %.2f mV %s, whole DAC bus at once %.2f mV'%(r[0][0] if r else 0,r[0][1] if r else '-',s))
print('ALL worst %.2f, sum of worst %.1f, bus worst %.2f sum %.1f'%(max(t[0] for t in T),sum(t[0] for t in T),max(t[1] for t in T),sum(t[1] for t in T)))
