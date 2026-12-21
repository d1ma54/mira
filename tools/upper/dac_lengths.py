#!/usr/bin/env python3
"""dac_lengths.py (run from the repo root): path length FPGA ball -> series array -> each DAC pad for every DAC data line and clock;
prints data-minus-clock length per channel (check against MS9714 setup / hold)."""
import pcbnew,re,collections,heapq,math
b=pcbnew.LoadBoard('hardware/AFE/MIRA_AFE.kicad_pcb'); mm=pcbnew.ToMM
c=b.GetConnectivity(); c.RecalculateRatsnest(); print('unrouted',c.GetUnconnectedCount(False))
nets=collections.defaultdict(list)
for t in b.GetTracks():
    n=t.GetNetname().split('/')[-1]
    if n.startswith('DAC_'): nets[n].append(t)
pads=collections.defaultdict(list)
for f in b.GetFootprints():
    for p in f.Pads():
        n=p.GetNetname().split('/')[-1]
        if n.startswith('DAC_'): pads[n].append((f.GetReference(),p.GetNumber(),p))
def key(pt,l): return (round(mm(pt.x),3),round(mm(pt.y),3),l)
def dist(net,src):
    g=collections.defaultdict(list); pts=collections.defaultdict(set)
    for t in nets[net]:
        if t.Type()==pcbnew.PCB_VIA_T:
            ls=[l for l in range(0,64) if b.IsLayerEnabled(l) and pcbnew.IsCopperLayer(l) and t.IsOnLayer(l)]
            ks=[key(t.GetPosition(),l) for l in ls]
            for a in ks:
                for q in ks:
                    if a!=q: g[a].append((q,0))
        else:
            a,q=key(t.GetStart(),t.GetLayer()),key(t.GetEnd(),t.GetLayer()); L=mm(t.GetLength())
            g[a].append((q,L)); g[q].append((a,L))
    segs=[(key(t.GetStart(),t.GetLayer()),key(t.GetEnd(),t.GetLayer())) for t in nets[net] if t.Type()!=pcbnew.PCB_VIA_T and t.GetClass()=='PCB_TRACK']
    for k in list(g):
        for a,q in segs:
            if k[2]!=a[2] or k==a or k==q: continue
            dx,dy=q[0]-a[0],q[1]-a[1]; L2=dx*dx+dy*dy
            if L2==0: continue
            u=((k[0]-a[0])*dx+(k[1]-a[1])*dy)/L2
            if 0<u<1 and math.hypot(k[0]-a[0]-u*dx,k[1]-a[1]-u*dy)<0.02:
                L=math.sqrt(L2); g[k]+= [(a,u*L),(q,(1-u)*L)]; g[a].append((k,u*L)); g[q].append((k,(1-u)*L))
    # pads: connect nodes within pad
    for ref,num,p in pads[net]:
        pk=('P',ref,num)
        for k in list(g):
            if k[0]!='P' and p.IsOnLayer(k[2]) and p.HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(k[0]),pcbnew.FromMM(k[1]))):
                g[pk].append((k,0)); g[k].append((pk,0))
        if pk not in g:
            c0=p.GetPosition(); cx,cy=mm(c0.x),mm(c0.y)
            near=[k for k in list(g) if k[0]!='P' and math.hypot(k[0]-cx,k[1]-cy)<0.35]
            for k in near: g[pk].append((k,0)); g[k].append((pk,0))
    d={src:0}; h=[(0,0,src)]; cnt=[0]
    while h:
        w,_,u=heapq.heappop(h)
        if w>d.get(u,1e9): continue
        for v,L in g[u]:
            if w+L<d.get(v,1e9): d[v]=w+L; cnt[0]+=1; heapq.heappush(h,(w+L,cnt[0],v))
    return {k:v for k,v in d.items() if k[0]=='P'}
res={}  # line -> {destref: total}
for n in sorted(nets):
    if not n.endswith('_F'): continue
    base=n[:-2]
    src=[('P',r,u) for r,u,p in pads[n] if r=='U201']
    if not src: print('no src',n); continue
    d1=dist(n,src[0]); rn=[(k,v) for k,v in d1.items() if k[1].startswith('RN')]
    if not rn: print('open F',n); continue
    rk,l1=rn[0]
    src2=[('P',r,u) for r,u,p in pads[base] if r==rk[1]]
    d2=dist(base,src2[0])
    res[base]={k[1]:l1+v for k,v in d2.items() if not k[1].startswith('RN')}
    res[base]['_f']=l1
# channel DAC refs: clock nets DAC_CLKn -> its DAC ref
clk={}
for n,r in res.items():
    m=re.match(r'DAC_CLK(\d+)',n)
    if m:
        for ref,L in r.items():
            if ref!='_f': clk[ref]=(int(m.group(1)),L)
print('clocks',len(clk))
rows=[]
for ref,(ch,Lc) in sorted(clk.items(),key=lambda x:x[1][0]):
    ds=[(n,r[ref]) for n,r in res.items() if ref in r and 'CLK' not in n]
    if not ds: print('no data',ref); continue
    mn=min(ds,key=lambda x:x[1]); mx=max(ds,key=lambda x:x[1])
    rows.append((ch,ref,len(ds),Lc,mn,mx))
    print('CH%-2d %-6s bits %d  clk %.1f mm  data %.1f (%s) .. %.1f (%s)  data-clk %.1f .. %.1f mm'%(ch,ref,len(ds),Lc,mn[1],mn[0],mx[1],mx[0],mn[1]-Lc,mx[1]-Lc))
lo=min(r[4][1]-r[3] for r in rows); hi=max(r[5][1]-r[3] for r in rows)
print('data-clk overall %.1f .. %.1f mm => %.0f .. %.0f ps at 7 ps/mm; spread %.0f ps'%(lo,hi,lo*7,hi*7,(hi-lo)*7))
print('max in-bus spread per channel %.1f mm'%max(r[5][1]-r[4][1] for r in rows))
print('F-part lengths: ',' '.join('%s %.1f'%(n[4:],r['_f']) for n,r in sorted(res.items())))
