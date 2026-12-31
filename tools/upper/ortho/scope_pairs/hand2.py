import pcbnew,sys,math
b=pcbnew.LoadBoard(sys.argv[1]); mm=pcbnew.ToMM; V=lambda q:pcbnew.VECTOR2I(round(q[0]*1e6),round(q[1]*1e6)); P=lambda v:(mm(v.x),mm(v.y)); KEEP=[]; VT=pcbnew.PCB_VIA_T; AT=pcbnew.PCB_ARC_T
def off(t): b.Remove(t); KEEP.append(t)
def ends(net,l,q,tol=.004): return [t for t in b.GetTracks() if t.GetNetname().split('/')[-1]==net and t.Type()!=VT and t.GetLayerName()==l and min(math.dist(P(t.GetStart()),q),math.dist(P(t.GetEnd()),q))<tol]
def fillet(net,l,q,r):
    T=[t for t in ends(net,l,q) if t.Type()!=AT]; assert len(T)==2,(net,q,len(T)); far=[]
    for t in T:
        s=math.dist(P(t.GetStart()),q)<.004; f=P(t.GetEnd() if s else t.GetStart()); L=math.dist(f,q); assert L>r+.01,(net,L); u=((f[0]-q[0])/L,(f[1]-q[1])/L); p=(q[0]+u[0]*r,q[1]+u[1]*r); (t.SetStart if s else t.SetEnd)(V(p)); far.append((p,u))
    (p1,u1),(p2,u2)=far; c=(q[0]+(u1[0]+u2[0])*r,q[1]+(u1[1]+u2[1])*r); h=math.hypot(u1[0]+u2[0],u1[1]+u2[1]); m=(c[0]-(u1[0]+u2[0])/h*r,c[1]-(u1[1]+u2[1])/h*r)
    a=pcbnew.PCB_ARC(b); a.SetStart(V(p1)); a.SetMid(V(m)); a.SetEnd(V(p2)); a.SetWidth(T[0].GetWidth()); a.SetLayer(T[0].GetLayer()); a.SetNet(T[0].GetNet()); b.Add(a); KEEP.append(a)
b.BuildConnectivity(); u0=b.GetConnectivity().GetUnconnectedCount(False)
fillet('PA_CONVST','In4.Cu',(59.35,37.0),.4); fillet('Net-(D510-K2)','B.Cu',(111.6,42.7),.3)
# the corner (62.95, 44.6) of D424: straight piece to the arc below
fillet('Net-(D424-K1{slash}A2)','F.Cu',(62.95,44.6),.3)
for net,x,y in (('Net-(D510-K2)',120.65,43.05),):
    for t in list(b.GetTracks()):
        if t.GetNetname()==net and t.Type()==VT and math.dist(P(t.GetPosition()),(x,y))<.01: off(t)
    for t in ends(net,'B.Cu',(x,y)): 
        off(t)
for t in ends('GND','B.Cu',(122.75,32.8625),.01)+ends('GND','B.Cu',(122.75,32.3),.01): 
    if t in KEEP: continue
    off(t)
for t in ends('GND','B.Cu',(121.95,43.48)):
    if t.Type()!=AT: (t.SetEnd if math.dist(P(t.GetEnd()),(121.95,43.48))<.01 else t.SetStart)(V((121.7,43.48)))
for t in [t for t in ends('Net-(D510-K2)','B.Cu',(121.45,33.425)) if mm(t.GetLength())<.5]: 
    L=mm(t.GetLength()); b.Remove(t); b.BuildConnectivity()
    if b.GetConnectivity().GetUnconnectedCount(False)>u0: b.Add(t)
    else: KEEP.append(t); print('stub off',round(L,2))
b.BuildConnectivity(); print('open',u0,b.GetConnectivity().GetUnconnectedCount(False)); b.Save(sys.argv[2])
