import pcbnew,math,sys,collections
b=pcbnew.LoadBoard('hardware/AFE/MIRA_AFE.kicad_pcb'); mm=pcbnew.ToMM
L={'F':pcbnew.F_Cu,'In1':pcbnew.In1_Cu,'In4':pcbnew.In4_Cu,'In6':pcbnew.In6_Cu,'B':pcbnew.B_Cu,'In3':pcbnew.In3_Cu}
REF={'Net-(U403A-+)','Net-(U403B-+)','Net-(U503A-+)','Net-(U503B-+)'}
obs=collections.defaultdict(list)  # layer -> (x0,y0,x1,y1,net) boxes inflated
for t in b.GetTracks():
    s,e=t.GetStart(),t.GetEnd(); n=t.GetNetname()
    if t.Type()==pcbnew.PCB_VIA_T:
        thr=t.GetViaType()==pcbnew.VIATYPE_THROUGH
        for k,l in L.items():
            if t.IsOnLayer(l):
                r=mm(t.GetWidth(l))/2+(0.40 if thr else 0.25)
                if thr: r=max(r,0.15+0.25+0.05)
                obs[k].append((mm(s.x)-r,mm(s.y)-r,mm(s.x)+r,mm(s.y)+r,n))
    else:
        k=[k for k,l in L.items() if l==t.GetLayer()]
        if not k: continue
        r=mm(t.GetWidth())/2+0.25
        obs[k[0]].append((min(mm(s.x),mm(e.x))-r,min(mm(s.y),mm(e.y))-r,max(mm(s.x),mm(e.x))+r,max(mm(s.y),mm(e.y))+r,n))
for f in b.GetFootprints():
    for p in f.Pads():
        bb=p.GetBoundingBox(); 
        for k,l in L.items():
            if p.IsOnLayer(l):
                obs[k].append((mm(bb.GetLeft())-0.25,mm(bb.GetTop())-0.25,mm(bb.GetRight())+0.25,mm(bb.GetBottom())+0.25,p.GetNetname()))
def blocked(k,y,x0,x1,own):
    iv=[]
    for a in obs[k]:
        if a[4] in own: continue
        if a[1]<y<a[3] and a[2]>x0 and a[0]<x1: iv.append((max(a[0],x0),min(a[2],x1)))
    iv.sort(); out=[]
    for i in iv:
        if out and i[0]<=out[-1][1]+0.01: out[-1][1]=max(out[-1][1],i[1])
        else: out.append([i[0],i[1]])
    return out
for span in ((28,82),(92,146)):
    print('=== span',span)
    for k in ('F','B','In4','In1','In6'):
        best=[]
        y=39.0
        while y<=45.05:
            bl=blocked(k,y,span[0],span[1],REF); tot=sum(q[1]-q[0] for q in bl)
            best.append((tot,round(y,2),bl)); y+=0.05
        best.sort(key=lambda x:x[0])
        free=[q[1] for q in best if q[0]==0]
        print(k,'fully free rows:',free[:40])
        if not free:
            for tot,y,bl in best[:4]: print('   y %.2f blocked %.1f mm:'%(y,tot),' '.join('%.1f-%.1f'%(q[0],q[1]) for q in bl)[:230])
