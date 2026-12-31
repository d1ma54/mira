import pcbnew,sys,math
b=pcbnew.LoadBoard(sys.argv[1]); mm=pcbnew.ToMM; V=lambda x,y:pcbnew.VECTOR2I_MM(x,y); KEEP=[]
D='Net-(D424-K1{slash}A2)'; A='Net-(U403A-+)'
is_=lambda q,x,y:math.hypot(mm(q.x)-x,mm(q.y)-y)<.004
def find(net,cls,l,a,c=None):
    r=[t for t in b.GetTracks() if t.GetNetname()==net and t.GetClass()==cls and (l is None or t.GetLayerName()==l) and ((is_(t.GetStart(),*a) and is_(t.GetEnd(),*(c or a))) or (is_(t.GetEnd(),*a) and is_(t.GetStart(),*(c or a))))]; assert len(r)==1,(net,cls,a,len(r)); return r[0]
def off(t): b.Remove(t); KEEP.append(t)
def tr(net,l,a,c,w=.1):
    t=pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(int(w*1e6)); t.SetLayer(b.GetLayerID(l)); t.SetNet(b.FindNet(net)); b.Add(t); KEEP.append(t)
# 1 via 0.007 mm too near
v=find(A,'PCB_VIA',None,(78.55,51.8)); v.SetPosition(V(78.53,51.8))
for l,c in (('In1.Cu',(78.7,51.8)),('In6.Cu',(78.05,51.8))): t=find(A,'PCB_TRACK',l,(78.55,51.8),c); (t.SetStart if is_(t.GetStart(),78.55,51.8) else t.SetEnd)(V(78.53,51.8))
# 2 two vias of one net side by side -> one
off(find(D,'PCB_VIA',None,(62.3,44.2)))
for cls,l,a,c in (('PCB_TRACK','F.Cu',(62.3,44.35),(62.3,44.2)),('PCB_ARC','F.Cu',(62.55,44.6),(62.3,44.35)),('PCB_TRACK','In6.Cu',(62.3,44.2),(62.3,44.05)),('PCB_ARC','In6.Cu',(62.3,44.05),(62.05,43.8))): off(find(D,cls,l,a,c))
for t in [t for t in b.GetTracks() if t.GetNetname()==D and t.GetLayerName()=='F.Cu' and (is_(t.GetStart(),62.55,44.6) or is_(t.GetEnd(),62.55,44.6))]: (t.SetStart if is_(t.GetStart(),62.55,44.6) else t.SetEnd)(V(62.95,44.6))
tr(D,'F.Cu',(62.95,44.6),(62.95,44.1)); tr(D,'In6.Cu',(62.55,43.8),(62.05,43.8))
# 3 ground tail of the diode that left (121.3, 42.48)
t=[t for t in b.GetTracks() if t.GetNetname()=='GND' and t.GetClass()=='PCB_TRACK' and t.GetLayerName()=='B.Cu' and is_(t.GetStart(),121.95,41.2475)|is_(t.GetEnd(),121.95,41.2475) and mm(t.GetLength())>2]; assert len(t)==1,len(t); t=t[0]; (t.SetEnd if is_(t.GetStart(),121.95,41.2475) else t.SetStart)(V(121.95,43.23))
off(next(t for t in b.GetTracks() if t.GetNetname()=='GND' and t.GetClass()=='PCB_ARC' and {round(mm(t.GetStart().y),2),round(mm(t.GetEnd().y),2)}=={43.73,43.48} and 121.6<mm(t.GetPosition().x)<122))
b.Save(sys.argv[2])
