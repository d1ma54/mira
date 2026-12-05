#!/usr/bin/env python3
"""power_feed.py board [part...] : parts band, c134, u104 (default: all). feeds of the cell-head power (AFE 0.16.x).
+3V3: the register band line V (y 46.65, F and B) gets six through vias down to the +3V3 plane on In3 (y 46.9, between head parts);
      a small +3V3 patch on In3 under each via joins it to the plane (the plane ends at y 46.85).
+2V8: C134 (output of U104) -> through via -> In4 -> the +2V8 axis via of cell 0 (the +2V8 plane on In3 under the heads)."""
import pcbnew,sys,math
sys.path.insert(0,'/home/dima54/Projects/mira-sandbox/work/restart/s3'); import geo
MM=pcbnew.FromMM; mm=pcbnew.ToMM
fn=sys.argv[1]; b=pcbnew.LoadBoard(fn); G=geo.Board(b)
def net(n): return b.FindNet(n)
def track(pts,layer,n,w):
    for (x1,y1),(x2,y2) in zip(pts,pts[1:]):
        t=pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(MM(x1),MM(y1))); t.SetEnd(pcbnew.VECTOR2I(MM(x2),MM(y2))); t.SetLayer(layer); t.SetWidth(MM(w)); t.SetNet(net(n)); b.Add(t)
def via(x,y,n):
    v=pcbnew.PCB_VIA(b); v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(pcbnew.F_Cu,pcbnew.B_Cu)
    v.SetPosition(pcbnew.VECTOR2I(MM(x),MM(y))); v.SetWidth(pcbnew.F_Cu,MM(0.5)); v.SetDrill(MM(0.3)); v.SetNet(net(n)); b.Add(v)
def split(n,layer,x,y):
    for t in list(b.GetTracks()):
        if t.Type()==pcbnew.PCB_VIA_T or t.GetNetname()!=n or t.GetLayer()!=layer: continue
        s,e=t.GetStart(),t.GetEnd()
        if abs(mm(s.y)-y)<0.005 and abs(mm(e.y)-y)<0.005 and min(mm(s.x),mm(e.x))+0.01<x<max(mm(s.x),mm(e.x))-0.01:
            ex,ey=mm(e.x),mm(e.y); t.SetEnd(pcbnew.VECTOR2I(MM(x),MM(y))); track([(x,y),(ex,ey)],layer,n,mm(t.GetWidth())); return True
    return False
PART=sys.argv[2:] or ['band','c134','u104']
V=46.65; VY=46.9
for x in ((43.5,59.5,75.5,98.0,107.5,123.5) if 'band' in PART else ()):
    assert G.free(x,VY,'+3V3',0.6),x
    via(x,VY,'+3V3')
    for L in (pcbnew.F_Cu,pcbnew.B_Cu):
        assert split('+3V3',L,x,V),(x,b.GetLayerName(L)); track([(x,V),(x,VY)],L,'+3V3',0.15)
    z=pcbnew.ZONE(b); z.SetLayer(pcbnew.In3_Cu); z.SetNet(net('+3V3')); z.SetAssignedPriority(5); z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL); z.SetMinThickness(MM(0.15)); z.SetLocalClearance(MM(0.2))
    o=z.Outline(); o.NewOutline()
    for px,py in ((x-0.4,46.6),(x+0.4,46.6),(x+0.4,47.2),(x-0.4,47.2)): o.Append(MM(px),MM(py))
    z.SetZoneName('+3V3 band feed'); b.Add(z)
# +2V8
UX,UY=36.05,44.25; AX,AY=30.3875,47.35
def c134():
  assert G.free(UX,UY,'+2V8',0.6)
  via(UX,UY,'+2V8'); track([(35.84,44.25),(UX,UY)],pcbnew.B_Cu,'+2V8',0.3)
  path=[(UX,UY),(UX,44.9),(AX,44.9),(AX,AY)]
  for (x1,y1),(x2,y2) in zip(path,path[1:]):
      n=max(1,int(math.hypot(x2-x1,y2-y1)/0.05))
      for k in range(n+1):
          x=x1+(x2-x1)*k/n; y=y1+(y2-y1)*k/n
          bl=G.block(x,y,'+2V8',0.15+0.35,[pcbnew.In4_Cu])
          assert not bl,(x,y,bl[:2])
  track(path,pcbnew.In4_Cu,'+2V8',0.3)
def u104():
  # output of U104 (pin 5) -> through via beside the pad -> In4 -> the via at C134
  vx,vy=37.26,40.27
  via(vx,vy,'+2V8'); track([(37.81,40.27),(vx,vy)],pcbnew.B_Cu,'+2V8',0.3)
  track([(vx,vy),(UX,vy),(UX,UY)],pcbnew.In4_Cu,'+2V8',0.3)
if 'c134' in PART: c134()
if 'u104' in PART: u104()
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn); print('saved')
