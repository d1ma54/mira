"""cmp.py OLD NEW : what changed on the other nets: length, vias; and noisy lines beside the analog pairs"""
import pcbnew,sys,re
from collections import defaultdict
mm=pcbnew.ToMM
def rd(f):
    b=pcbnew.LoadBoard(f); L=defaultdict(float); v=defaultdict(int)
    for t in b.GetTracks():
        n=t.GetNetname()
        if t.Type()==pcbnew.PCB_VIA_T: v[n]+=1
        else: L[n]+=mm(t.GetLength())
    P={f_.GetReference():(f_.GetPosition().x,f_.GetPosition().y,f_.GetOrientationDegrees(),f_.GetLayer()) for f_ in b.GetFootprints()}
    return L,v,P
a,b=rd(sys.argv[1]),rd(sys.argv[2]); rows=[]
for n in sorted(set(a[0])|set(b[0])):
    d=b[0][n]-a[0][n]
    if (abs(d)>.3 or a[1][n]!=b[1][n]) and not re.search(r'Net-\(D[45]\d\d-K1',n): rows.append((d,n.split('/')[-1],round(a[0][n],1),round(b[0][n],1),a[1][n],b[1][n]))
for r in sorted(rows,reverse=True): print('%+.1f %s %s -> %s vias %d -> %d'%r)
print('parts moved',[r for r in a[2] if a[2][r]!=b[2].get(r)]); print('sum of changes',round(sum(r[0] for r in rows),1),'vias',sum(r[5]-r[4] for r in rows))
