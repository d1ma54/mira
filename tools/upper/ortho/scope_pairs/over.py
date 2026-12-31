"""over.py BOARD : length of foreign tracks lying along (within 0.15 mm, neighbouring layer without ground between, or beside within 0.3 mm on one layer) the fast pairs, sampling clocks and the quiet lines I_SLOW, references"""
import pcbnew,math,sys,re
from collections import defaultdict
b=pcbnew.LoadBoard(sys.argv[1]); mm=pcbnew.ToMM; VT=pcbnew.PCB_VIA_T; G=defaultdict(list); T=[]
FAST=re.compile(r'^(S[AB]_(D[PN]\d|DCO|FCO|CLK_)|TX\d|RX\d|TRIG_|LINK_CLK)'); QUIET=re.compile(r'^(I_SLOW\d|Net-\(U[45]0[23][AB]-\+)'); SKIP=re.compile(r'^(GND|\+|-1|AVCC|VREF)')
def smp(t):
    s,e=t.GetStart(),t.GetEnd(); L=mm(t.GetLength()); n=max(1,round(L/.1)); 
    if t.Type()==pcbnew.PCB_ARC_T: m=t.GetMid(); return [(mm(q.x),mm(q.y),L/3) for q in (s,m,e)]
    return [(mm(s.x)+(mm(e.x)-mm(s.x))*(i+.5)/n,mm(s.y)+(mm(e.y)-mm(s.y))*(i+.5)/n,L/n) for i in range(n)]
for t in b.GetTracks():
    if t.Type()==VT: continue
    n=t.GetNetname().split('/')[-1]; p=smp(t); T.append((t.GetLayerName(),n,p))
    if not SKIP.search(n) and mm(t.GetWidth())<.29:
        for x,y,_ in p: G[(t.GetLayerName(),int(x*2),int(y*2))].append((x,y,n))
ADJ={'F.Cu':'In1.Cu','In1.Cu':'F.Cu','In6.Cu':'B.Cu','B.Cu':'In6.Cu'}; R=defaultdict(float)
stem=lambda n:re.sub(r'(_P|_N)$','',re.sub(r'D[PN](\d)',r'D\1',n))
for l,n,p in T:
    k='fast' if FAST.search(n) else 'quiet' if QUIET.search(n) else None
    if not k: continue
    for x,y,d in p:
        s=set()
        for L,r in ((ADJ.get(l),.15),(l,.4)):
            for i in (-1,0,1):
                for j in (-1,0,1):
                    for q in G.get((L,int(x*2)+i,int(y*2)+j),()):
                        if stem(q[2])!=stem(n) and math.hypot(x-q[0],y-q[1])<r and not (k=='fast' and FAST.search(q[2]) and L==l) and not (k=='quiet' and QUIET.search(q[2])): s.add((q[2],'side' if L==l else 'over'))
        for q in s: R[(k,n)+q]+=d
for k,v in sorted(R.items()):
    if v>.8: print(*k,round(v,1))
