#!/usr/bin/env python3
"""spi_stubs_fine.py board : fine-grid (0.025 mm) escape of single FPGA balls left over by spi_stubs.py (J15, J2 on 05.12); F or In1, 0/45/90."""
import sys,math,heapq,pcbnew
sys.path.insert(0,'/home/dima54/Projects/mira-sandbox/work/restart/s3'); import geo
mm=pcbnew.ToMM; MM=pcbnew.FromMM
fn=sys.argv[1]; G=geo.Board(fn); b=G.b
U=b.FindFootprintByReference('U201'); P={p.GetNumber():p for p in U.Pads()}
XS=sorted(set(round(mm(p.GetPosition().x),3) for p in U.Pads()))
W=0.09; ST=0.025
for t in []:
    if t.Type()!=pcbnew.PCB_VIA_T and t.GetNetname().split('/')[-1] in ('SA_SDIO','SB_SCLK'): b.Remove(t)
G=geo.Board(b)
def bad(x,y,net,L):
    cl=0.1 if XS[0]-1.0<=x<=XS[-1]+1.0 else 0.2
    return bool(G.block(x,y,net,W/2+cl+0.005,[L]))
def micro(x,y,net):
    if any(t.Type()==pcbnew.PCB_VIA_T and abs(mm(t.GetPosition().x)-x)<0.01 and abs(mm(t.GetPosition().y)-y)<0.01 for t in b.GetTracks()): return
    v=pcbnew.PCB_VIA(b); v.SetViaType(pcbnew.VIATYPE_MICROVIA); v.SetLayerPair(pcbnew.F_Cu,pcbnew.In1_Cu); v.SetPosition(pcbnew.VECTOR2I(MM(x),MM(y))); v.SetWidth(pcbnew.F_Cu,MM(0.25)); v.SetDrill(MM(0.1)); v.SetNet(b.FindNet(net)); b.Add(v); G.add_item(v)
for ball,s in (('J15',-1),('J2',1)):
  for L in (pcbnew.In1_Cu,pcbnew.F_Cu):
      p=P[ball]; net=p.GetNetname(); x0,y0=mm(p.GetPosition().x),mm(p.GetPosition().y)
      xend=(XS[0]-1.5) if s<0 else (XS[-1]+1.5)
      start=(0,0); prev={}; dist={start:0}; pq=[(0,0,0)]; goal=None
      D=[(1,0,1),(-1,0,1),(0,1,1),(0,-1,1),(1,1,1.414),(1,-1,1.414),(-1,1,1.414),(-1,-1,1.414)]
      while pq:
          d,i,j=heapq.heappop(pq)
          if d>dist[(i,j)]: continue
          x=x0+i*ST; y=y0+j*ST
          if (x-xend)*s>=0: goal=(i,j); break
          for di,dj,w in D:
              a,c=i+di,j+dj; xx,yy=x0+a*ST,y0+c*ST
              if abs(c*ST)>1.7 or (xx-x0)*s<-0.3: continue
              pd=prev.get((i,j)); turn=0.4 if pd and (i-pd[0],j-pd[1])!=(di,dj) else 0
              nd=d+w+turn
              if nd<dist.get((a,c),1e9) and (math.hypot(xx-x0,yy-y0)<0.13 or not bad(xx,yy,net,L)):
                  dist[(a,c)]=nd; prev[(a,c)]=(i,j); heapq.heappush(pq,(nd,a,c))
      if not goal: print(ball,b.GetLayerName(L),'no path'); continue
      path=[goal]
      while path[-1] in prev: path.append(prev[path[-1]])
      pts=[(x0+i*ST,y0+j*ST) for i,j in reversed(path)]
      out=[pts[0]]
      for k in range(1,len(pts)-1):
          a,q,c=out[-1],pts[k],pts[k+1]
          if abs((q[0]-a[0])*(c[1]-a[1])-(q[1]-a[1])*(c[0]-a[0]))>1e-9: out.append(q)
      out.append(pts[-1])
      for (x1,y1),(x2,y2) in zip(out,out[1:]):
          t=pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(MM(x1),MM(y1))); t.SetEnd(pcbnew.VECTOR2I(MM(x2),MM(y2))); t.SetLayer(L); t.SetWidth(MM(W)); t.SetNet(p.GetNet()); b.Add(t); G.add_item(t)
      if L==pcbnew.In1_Cu: micro(x0,y0,net)
      print(ball,net.split('/')[-1],b.GetLayerName(L),'segments',len(out)-1,[(round(a,2),round(c,2)) for a,c in out]); break
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn); print('saved')
