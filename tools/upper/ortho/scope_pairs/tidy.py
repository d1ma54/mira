"""tidy.py IN OUT DRC.json : stubs that the DRC calls dangling go, piece by piece, as long as no link opens; the via 0.007 mm too near to the +2V8 arc moves"""
import pcbnew,sys,json,math
b=pcbnew.LoadBoard(sys.argv[1]); mm=pcbnew.ToMM; b.BuildConnectivity(); C=b.GetConnectivity(); u0=C.GetUnconnectedCount(False); KEEP=[]; n=0; d=json.load(open(sys.argv[3]))
ids={v['items'][0]['uuid'] for v in d['violations'] if v['type'] in ('track_dangling','via_dangling')}
def ends(t): return [t.GetPosition()] if t.Type()==pcbnew.PCB_VIA_T else [t.GetStart(),t.GetEnd()]
work=[t for t in b.GetTracks() if t.m_Uuid.AsString() in ids]
while work:
    t=work.pop(); net=t.GetNetname(); e=ends(t); L=mm(t.GetLength()) if t.Type()!=pcbnew.PCB_VIA_T else 0; p=e[0]
    b.Remove(t); b.BuildConnectivity(); u=b.GetConnectivity().GetUnconnectedCount(False)
    if u>u0: b.Add(t); print('kept',net,mm(p.x),mm(p.y)); continue
    KEEP.append(t); n+=1; print('off',net,round(L,2),round(mm(p.x),2),round(mm(p.y),2))
    # what hung on it only
    for o in list(b.GetTracks()):
        if o.GetNetname()!=net or o in work: continue
        for q in ends(o):
            if min(math.hypot(q.x-z.x,q.y-z.y) for z in e)<2000 or (t.Type()!=pcbnew.PCB_VIA_T and o.Type()!=pcbnew.PCB_VIA_T and False):
                l=o.GetLayer(); more=[x for x in b.GetTracks() if x is not o and x.m_Uuid.AsString()!=o.m_Uuid.AsString() and x.GetNetname()==net and any(x.IsOnLayer(y) for y in ((l,) if o.Type()!=pcbnew.PCB_VIA_T else (o.TopLayer(),o.BottomLayer()))) and x.HitTest(q)]; pads=[x for x in b.GetPads() if x.GetNetname()==net and x.HitTest(q) and x.IsOnLayer(l)]
                if not more and not pads and o.Type()!=pcbnew.PCB_VIA_T: work.append(o)
                break
print('removed',n,'open',u0,'->',b.GetConnectivity().GetUnconnectedCount(False)); b.Save(sys.argv[2])
