#!/usr/bin/env python3
"""fanout_from_0151.py old.kicad_pcb board : FPGA (U201) fan-out of AFE 0.15.1 moved onto the present FPGA position (step 6.1).
Items (tracks, vias) of the old board lying entirely in the ball field + MARGIN are copied with the FPGA offset (dx, dy);
straight tracks that leave the field are cut at its border (escape stubs).
Net of a copied item = net of the same ball on the present board (mapped through the old ball of that net);
GND / power keep their names; items of nets without a present ball are skipped."""
import sys,re,collections,pcbnew
mm=pcbnew.ToMM; MM=pcbnew.FromMM
old=pcbnew.LoadBoard(sys.argv[1]); fn=sys.argv[2]; b=pcbnew.LoadBoard(fn)
Uo=old.FindFootprintByReference('U201'); Un=b.FindFootprintByReference('U201')
dx=mm(Un.GetPosition().x)-mm(Uo.GetPosition().x); dy=mm(Un.GetPosition().y)-mm(Uo.GetPosition().y)
assert Uo.GetOrientationDegrees()==Un.GetOrientationDegrees()
oball=collections.defaultdict(list)
for p in Uo.Pads(): oball[p.GetNetname()].append(p.GetNumber())
nball={p.GetNumber():p.GetNetname() for p in Un.Pads()}
xs=[mm(p.GetPosition().x) for p in Uo.Pads()]; ys=[mm(p.GetPosition().y) for p in Uo.Pads()]
M=1.5; X0,X1,Y0=min(xs)-M,max(xs)+M,min(ys)-M; Y1=max(ys)+0.9
def isP(n): return n=='GND' or n.startswith('+') or 'VCC' in n or n=='Net-(C210-Pad1)'
oxy={p.GetNumber():(mm(p.GetPosition().x),mm(p.GetPosition().y)) for p in Uo.Pads()}
XB0,XB1,YB0,YB1=min(v[0] for v in oxy.values()),max(v[0] for v in oxy.values()),min(v[1] for v in oxy.values()),max(v[1] for v in oxy.values())
def south(ball):
    x,y=oxy[ball]; d={'W':x-XB0,'E':XB1-x,'N':y-YB0,'S':YB1-y}; return min(d,key=d.get)=='S'
def newnet(n):
    if isP(n): return n
    bl=oball.get(n)
    if not bl or len(bl)!=1: return None
    if south(bl[0]): return None    # south side: lane ends of the cells come up under the FPGA now; routed anew in 6.3 / 6.4
    m=nball.get(bl[0])
    return None if (not m or m.startswith('unconnected')) else m
log=collections.Counter(); skipped=collections.Counter()
def inside(pts): return all(X0<=mm(q.x)<=X1 and Y0<=mm(q.y)<=Y1 for q in pts)
def inpt(x,y): return X0<=x<=X1 and Y0<=y<=Y1
def clip(ax,ay,bx,by):
    # (ax,ay) inside, (bx,by) outside: point where the segment leaves the rectangle
    lo,hi=0.0,1.0
    for _ in range(60):
        m=(lo+hi)/2
        if inpt(ax+(bx-ax)*m,ay+(by-ay)*m): lo=m
        else: hi=m
    return ax+(bx-ax)*lo,ay+(by-ay)*lo
for t in old.GetTracks():
    pts=[t.GetPosition()] if t.Type()==pcbnew.PCB_VIA_T else [t.GetStart(),t.GetEnd()]
    if not inside(pts):
        # a straight track leaving the field: keep the inside piece up to the field border (escape stub)
        if t.Type() in (pcbnew.PCB_VIA_T,pcbnew.PCB_ARC_T): continue
        (ax,ay),(bx,by)=[(mm(q.x),mm(q.y)) for q in pts]
        if inpt(ax,ay)==inpt(bx,by): continue
        if not inpt(ax,ay): ax,ay,bx,by=bx,by,ax,ay
        n=newnet(t.GetNetname())
        if n is None or not b.FindNet(n): skipped[t.GetNetname().split('/')[-1]]+=1; continue
        cx,cy=clip(ax,ay,bx,by)
        if abs(cx-ax)+abs(cy-ay)<0.01: continue
        c=pcbnew.PCB_TRACK(b); c.SetStart(pcbnew.VECTOR2I(MM(ax+dx),MM(ay+dy))); c.SetEnd(pcbnew.VECTOR2I(MM(cx+dx),MM(cy+dy)))
        c.SetLayer(t.GetLayer()); c.SetWidth(t.GetWidth()); c.SetNet(b.FindNet(n)); b.Add(c); log['clipped at the field border']+=1
        continue
    n=newnet(t.GetNetname())
    if n is None or not b.FindNet(n): skipped[t.GetNetname().split('/')[-1]]+=1; continue
    c=t.Duplicate(); c.SetParent(b)
    c=pcbnew.Cast_to_PCB_VIA(c) if t.Type()==pcbnew.PCB_VIA_T else (pcbnew.Cast_to_PCB_ARC(c) if t.Type()==pcbnew.PCB_ARC_T else pcbnew.Cast_to_PCB_TRACK(c))
    c.Move(pcbnew.VECTOR2I(MM(dx),MM(dy))); c.SetNet(b.FindNet(n)); b.Add(c)
    log['via' if t.Type()==pcbnew.PCB_VIA_T else 'track/arc']+=1
    if n!=t.GetNetname(): log['net changed']+=1
print('offset',round(dx,3),round(dy,3),'copied',dict(log)); print('skipped (no present ball):',dict(skipped))
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn); print('saved')
