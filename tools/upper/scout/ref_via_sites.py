import pcbnew,math
b=pcbnew.LoadBoard('hardware/AFE/MIRA_AFE.kicad_pcb'); mm=pcbnew.ToMM
REF=['Net-(U403A-+)','Net-(U403B-+)','Net-(U503A-+)','Net-(U503B-+)']
tr=[];vi=[];pads=[]
for t in b.GetTracks():
    if t.Type()==pcbnew.PCB_VIA_T: vi.append((mm(t.GetPosition().x),mm(t.GetPosition().y),mm(t.GetWidth(t.TopLayer()))/2,t.GetNetname()))
    else: tr.append((mm(t.GetStart().x),mm(t.GetStart().y),mm(t.GetEnd().x),mm(t.GetEnd().y),mm(t.GetWidth())/2,t.GetLayer(),t.GetNetname()))
for f in b.GetFootprints():
    for p in f.Pads():
        q=p.GetBoundingBox(); pads.append((mm(q.GetLeft()),mm(q.GetTop()),mm(q.GetRight()),mm(q.GetBottom()),p.GetNetname()))
def sd(px,py,a):
    x1,y1,x2,y2=a[:4];dx,dy=x2-x1,y2-y1;L=dx*dx+dy*dy
    k=0 if L==0 else max(0,min(1,((px-x1)*dx+(py-y1)*dy)/L));return math.hypot(px-x1-k*dx,py-y1-k*dy)
def rd(px,py,r):return math.hypot(max(r[0]-px,0,px-r[2]),max(r[1]-py,0,py-r[3]))
def via_ok(x,y,net):
    R=0.225+0.35+0.03
    near=[a for a in tr if a[6]!=net and min(a[0],a[2])-1<x<max(a[0],a[2])+1 and min(a[1],a[3])-1<y<max(a[1],a[3])+1]
    return all(sd(x,y,a)>=R+a[4] for a in near) and all(math.hypot(x-v[0],y-v[1])>=R+v[2] for v in vi) and all(rd(x,y,p)>=R for p in pads if p[0]-1<x<p[2]+1 and p[1]-1<y<p[3]+1)
def lane_clear(x,y0,y1,layer,net):   # straight extension of the lane from y0 up to y1 on its layer
    for a in tr:
        if a[5]!=layer or a[6]==net: continue
        if min(a[0],a[2])-0.4<x<max(a[0],a[2])+0.4 and min(a[1],a[3])-0.4<y0 and max(a[1],a[3])+0.4>y1:
            n=int((y0-y1)/0.05)+1
            if any(sd(x,y0-(y0-y1)*i/n,a)<0.25+a[4] for i in range(n+1)): return False
    return True

ends=[]
for net in REF:
    for a in tr:
        if a[6]==net and abs(a[0]-a[2])<0.01 and min(a[1],a[3])<45.35: ends.append((a[0],min(a[1],a[3]),a[5],net))
ends.sort(); placed=[]; out=[]
for x,ye,lay,net in ends:
    best=None
    TR=[a for a in tr if a[6]!=net and min(a[0],a[2])<x+3.2 and max(a[0],a[2])>x-3.2 and min(a[1],a[3])<ye+1 and max(a[1],a[3])>ye-5.6]
    VI=[v for v in vi if abs(v[0]-x)<3.2 and ye-5.6<v[1]<ye+1]; PD=[p for p in pads if p[0]<x+3.2 and p[2]>x-3.2 and p[1]<ye+1 and p[3]>ye-5.6]
    R=0.225+0.35+0.03
    def vok(xx,y): return all(math.hypot(xx-v[0],y-v[1])>=R+v[2] for v in VI) and all(rd(xx,y,p)>=R for p in PD) and all(sd(xx,y,a)>=R+a[4] for a in TR)
    for iy in range(0,90):
        y=ye-0.05*iy
        for ix in range(-40,41):
            xx=x+0.05*ix; cost=abs(xx-x)*2+(ye-y)
            if best and cost>=best[0]: continue
            if all(math.hypot(xx-p[0],y-p[1])>=0.8 for p in placed) and vok(xx,y): best=(cost,xx,y)
    if best: placed.append((best[1],best[2]))
    out.append((x,b.GetLayerName(lay)[:3],net[5:10],best))
import collections
print('sites found',sum(1 for o in out if o[3]),'of',len(out))
for o in out: print('%.2f %s %s ->'%o[:3], 'dx %+.2f y %.2f'%(o[3][1]-o[0],o[3][2]) if o[3] else 'NONE')
