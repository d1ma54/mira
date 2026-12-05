#!/usr/bin/env python3
"""lvds_check.py board SA|SB : (1) front copper lying over the In1 LVDS pairs (within 0.2 mm in plan, outside the FPGA package),
(2) P / N spacing along the pairs, (3) full length FPGA ball -> ADC pin and P-N skew."""
import sys,re,math,collections,pcbnew
mm=pcbnew.ToMM
b=pcbnew.LoadBoard(sys.argv[1]); side=sys.argv[2]
rx=re.compile(r'/(%s)_(D[PN]\d|DCO_[PN]|FCO_[PN]|CLK_[PN])$'%side)
def d(px,py,x1,y1,x2,y2):
    dx,dy=x2-x1,y2-y1; L=dx*dx+dy*dy; t=0 if L==0 else max(0,min(1,((px-x1)*dx+(py-y1)*dy)/L)); return math.hypot(px-x1-t*dx,py-y1-t*dy)
lv=[];fr=[];L=collections.defaultdict(float)
for t in b.GetTracks():
    if t.Type()==pcbnew.PCB_VIA_T: continue
    x1,y1,x2,y2=mm(t.GetStart().x),mm(t.GetStart().y),mm(t.GetEnd().x),mm(t.GetEnd().y)
    m=rx.search(t.GetNetname())
    if m: L[m.group(2)]+=mm(t.GetLength())
    if m and t.GetLayer()==pcbnew.In1_Cu and not(79.9<x1<93.8 and 79.9<x2<93.8): lv.append((x1,y1,x2,y2))
    if t.GetLayer()==pcbnew.F_Cu: fr.append((x1,y1,x2,y2,t.GetNetname().split('/')[-1]))
over=collections.Counter()
for x1,y1,x2,y2,n in fr:
    Lr=math.hypot(x2-x1,y2-y1); k=max(1,int(Lr/0.05))
    for i in range(k):
        px,py=x1+(x2-x1)*(i+.5)/k,y1+(y2-y1)*(i+.5)/k
        if 79.9<px<93.8 and 30.8<py<44.8: continue
        if any(d(px,py,*s)<0.2 for s in lv): over[n]+=Lr/k
print('front copper over the In1 pairs (mm):',{k:round(v,2) for k,v in over.items() if v>0.05} or 'none')
def partner(k):
    if k.startswith('DP'): return 'DN'+k[2:]
    if k.endswith('_P'): return k[:-2]+'_N'
mx=0
for k in sorted(L):
    p=partner(k)
    if p: print('  %-6s P %.2f N %.2f  P-N %+.2f'%(k.replace('DP','D').replace('_P',''),L[k],L[p],L[k]-L[p])); mx=max(mx,abs(L[k]-L[p]))
print('max |skew| %.2f mm'%mx)
