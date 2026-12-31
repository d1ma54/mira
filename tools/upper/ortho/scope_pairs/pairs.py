"""pairs.py BOARD : how the two wires of each analog pair run: length, share beside each other (gap up to 0.3 mm, same layer), vias"""
import pcbnew,math,sys
from collections import defaultdict
b=pcbnew.LoadBoard(sys.argv[1]); mm=pcbnew.ToMM; VT=pcbnew.PCB_VIA_T
P={(f.GetReference(),p.GetNumber()):p.GetNetname() for f in b.GetFootprints() for p in f.Pads()}; T=defaultdict(list); [T[t.GetNetname()].append(t) for t in b.GetTracks()]
def smp(t):
    s,e=t.GetStart(),t.GetEnd(); L=mm(t.GetLength()); n=max(1,round(L/.1))
    if t.Type()==pcbnew.PCB_ARC_T:
        c=t.GetCenter(); r=math.hypot(s.x-c.x,s.y-c.y); a0=math.atan2(s.y-c.y,s.x-c.x); an=t.GetAngle().AsRadians(); return [(mm(c.x+r*math.cos(a0+an*(i+.5)/n)),mm(c.y+r*math.sin(a0+an*(i+.5)/n)),L/n) for i in range(n)]
    return [(mm(s.x)+(mm(e.x)-mm(s.x))*(i+.5)/n,mm(s.y)+(mm(e.y)-mm(s.y))*(i+.5)/n,L/n) for i in range(n)]
S=[0,0,0]
for a in (4,5):
    for k in range(8):
        n=[P[(f'R{a}{j+6*k}','2')] for j in (14,15)]; pt=[[(t.GetLayer(),*z) for t in T[x] if t.Type()!=VT for z in smp(t)] for x in n]; L=[sum(z[3] for z in q) for q in pt]; v=[sum(t.Type()==VT for t in T[x]) for x in n]
        nr=[sum(z[3] for z in pt[i] if any(q[0]==z[0] and abs(q[1]-z[1])<.41 and abs(q[2]-z[2])<.41 and math.hypot(q[1]-z[1],q[2]-z[2])<.41 for q in pt[1-i])) for i in (0,1)]
        S[0]+=sum(L); S[1]+=sum(nr); S[2]+=sum(v); print(f'U{a}{3+k:02d} length {L[0]:.1f} {L[1]:.1f}  beside {100*sum(nr)/max(sum(L),1e-9):.0f}%  apart {L[0]-nr[0]:.1f} {L[1]-nr[1]:.1f}  vias {v[0]} {v[1]}')
print(f'all: length {S[0]:.0f} mm, beside {100*S[1]/S[0]:.0f}%, vias {S[2]}')
