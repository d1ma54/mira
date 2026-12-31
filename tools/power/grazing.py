"""Track ends that only graze other copper of their net: the middle of the end lies outside it. KiCad counts the slightest touch as connected, etching may open it.

PYTHONPATH=<venv with shapely> /usr/bin/python3 tools/power/grazing.py board.kicad_pcb -> one line per place; "common" = size of the copper both share, mm"""
import sys,math,pcbnew
from shapely.geometry import LineString,Point,Polygon
from shapely.ops import unary_union
from shapely import affinity
b=pcbnew.LoadBoard(sys.argv[1]); cu=list(b.GetEnabledLayers().CuStack()); mm=1e6
def poly(ps):
    out=[]
    for i in range(ps.OutlineCount()):
        o=ps.Outline(i); P=Polygon([(o.CPoint(k).x/mm,o.CPoint(k).y/mm) for k in range(o.PointCount())],[[(h.CPoint(k).x/mm,h.CPoint(k).y/mm) for k in range(h.PointCount())] for h in [ps.Hole(i,j) for j in range(ps.HoleCount(i))]])
        out.append(P.buffer(0))
    return unary_union(out) if out else Polygon()
items={}
def add(n,l,kind,o,shape,ends,tag): items.setdefault((n,l),[]).append((kind,shape,ends,tag))
E=0.002*mm
for t in b.GetTracks():
    n=t.GetNetname()
    for l in cu:
        if not t.IsOnLayer(l): continue
        ps=pcbnew.SHAPE_POLY_SET(); t.TransformShapeToPolygon(ps,l,0,int(E),pcbnew.ERROR_INSIDE)
        e=[] if t.GetClass()=='PCB_VIA' else [(t.GetStart().x/mm,t.GetStart().y/mm),(t.GetEnd().x/mm,t.GetEnd().y/mm)]
        add(n,l,t.GetClass(),t,poly(ps),e,(t.GetWidth(l) if t.GetClass()=='PCB_VIA' else t.GetWidth())/mm)
for f in b.GetFootprints():
    for p in f.Pads():
        for l in cu:
            if p.IsOnLayer(l):
                ps=pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(ps,l,0,int(E),pcbnew.ERROR_INSIDE); add(p.GetNetname(),l,'PAD',p,poly(ps),[],f.GetReference()+'.'+p.GetNumber())
for z in b.Zones():
    if z.GetIsRuleArea(): continue
    for l in cu:
        if z.IsOnLayer(l) and z.HasFilledPolysForLayer(l): add(z.GetNetname(),l,'ZONE',z,poly(pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(l))),[],'')
bad=0
for (n,l),L in items.items():
    if n=='' : continue
    for i,(k,s,ends,w) in enumerate(L):
        for e in ends:
            near=[q for j,q in enumerate(L) if j!=i and q[1].distance(Point(e))<w/2+.01]
            if any(q[1].buffer(1e-4).contains(Point(e)) for q in near): continue
            # what copper is within the end: width of the common part with the rest
            c=Point(e).buffer(w/2*1.02); common=unary_union([q[1].intersection(s) for q in near]) if near else Polygon()
            ext=0
            if not common.is_empty: 
                r=common.minimum_rotated_rectangle; 
                if r.geom_type=='Polygon':
                    x=list(r.exterior.coords); ext=max(math.dist(x[0],x[1]),math.dist(x[1],x[2]))
                    mn=min(math.dist(x[0],x[1]),math.dist(x[1],x[2]))
                else: mn=0
            else: mn=0
            bad+=1; print(n.split('/')[-1],b.GetLayerName(l),k,'end',tuple(round(v,3) for v in e),'w',round(w,3),'common %.3f x %.3f'%(ext,mn),[q[0]+' '+str(q[3]) for q in near][:4])
print('ends that miss the copper',bad)
