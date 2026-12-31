import pcbnew,sys,math
b=pcbnew.LoadBoard(sys.argv[1]); mm=pcbnew.ToMM; V=lambda x,y:pcbnew.VECTOR2I(round(x*1e6),round(y*1e6)); K=[]
def cut(net,l,e):
    P=lambda v:(mm(v.x),mm(v.y)); n4=lambda p,q:math.dist(p,q)<.002
    r=[t for t in b.GetTracks() if t.GetNetname().split('/')[-1]==net and t.GetLayerName()==l and t.GetClass()!='PCB_VIA' and (n4(P(t.GetStart()),e[0]) and n4(P(t.GetEnd()),e[1]) or n4(P(t.GetStart()),e[1]) and n4(P(t.GetEnd()),e[0]))]
    assert len(r)==1,(net,e,len(r)); n=r[0].GetNet(); b.Remove(r[0]); K.append(r[0]); return n
def put(n,l,p,q,c=None):
    o=pcbnew.PCB_ARC(b) if c else pcbnew.PCB_TRACK(b); o.SetStart(V(*p)); o.SetEnd(V(*q))
    if c: R=math.dist(p,c); m=((p[0]+q[0])/2-c[0],(p[1]+q[1])/2-c[1]); h=math.hypot(*m); o.SetMid(V(c[0]+m[0]/h*R,c[1]+m[1]/h*R))
    o.SetWidth(100000); o.SetLayer(b.GetLayerID(l)); o.SetNet(n); b.Add(o); K.append(o)
D='Net-(D425-K1{slash}A2)'; n=cut(D,'F.Cu',[(70.3175,44.375),(69.8425,43.9)]); cut(D,'F.Cu',[(70.7925,44.85),(70.3175,44.375)])
put(n,'F.Cu',(69.8425,43.9),(70.3375,44.395),(69.8425,44.395)); put(n,'F.Cu',(70.3375,44.395),(70.7925,44.85),(70.7925,44.395))
S='SRR_SCK'; B='B.Cu'; n=cut(S,B,[(104.775,45.65),(104.775,45.5)])
for e in ([(99.0,45.95),(104.475,45.95)],[(105.0,45.8),(104.925,45.8)],[(104.925,45.8),(104.775,45.65)],[(105.4,45.4),(105.2,45.6)],[(105.2,45.6),(105.0,45.8)],[(104.475,45.95),(104.775,45.65)]): cut(S,B,e)
put(n,B,(104.775,45.5),(104.775,45.8)); put(n,B,(99.0,45.95),(104.625,45.95)); put(n,B,(104.625,45.95),(104.775,45.8),(104.625,45.8)); put(n,B,(104.775,45.8),(104.925,45.95),(104.925,45.8))
put(n,B,(104.925,45.95),(105.1625,45.7125),(104.925,45.7125)); put(n,B,(105.1625,45.7125),(105.1625,45.6375)); put(n,B,(105.1625,45.6375),(105.4,45.4),(105.4,45.6375)); put(n,B,(104.625,45.95),(104.925,45.95))
for z in list(b.Zones()):
    c=z.GetBoundingBox().GetCenter()
    if z.IsTeardropArea() and (z.GetNetname()==D and math.dist((mm(c.x),mm(c.y)),(71.05,44.85))<.5 or z.GetNetname().endswith(S) and math.dist((mm(c.x),mm(c.y)),(104.775,45.5))<.5): b.Remove(z); K.append(z); print('drop off',z.GetNetname())
b.Save(sys.argv[2])
