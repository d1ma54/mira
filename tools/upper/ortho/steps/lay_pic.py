# lay_pic.py BOARD LAYER X0 Y0 X1 Y1 SCALE OUT : one copper layer; diagonals red, 0/90 blue, arcs green, supplies grey
import pcbnew,sys,math
from PIL import Image,ImageDraw
b=pcbnew.LoadBoard(sys.argv[1]); L=b.GetLayerID(sys.argv[2]); x0,y0,x1,y1,s=map(float,sys.argv[3:8]); im=Image.new('RGB',(int((x1-x0)*s),int((y1-y0)*s)),(12,14,20)); d=ImageDraw.Draw(im); M=lambda v:((v.x/1e6-x0)*s,(v.y/1e6-y0)*s)
for p in b.GetPads():
    if p.IsOnLayer(L):
        q=p.GetEffectivePolygon(L,0); o=q.Outline(0); d.polygon([M(o.CPoint(i)) for i in range(o.PointCount())],fill=(70,74,84))
for t in b.GetTracks():
    if t.Type()==pcbnew.PCB_VIA_T:
        if t.IsOnLayer(L): c=M(t.GetPosition()); r=t.GetWidth(L)/2e6*s; d.ellipse((c[0]-r,c[1]-r,c[0]+r,c[1]+r),fill=(150,130,60))
for t in b.GetTracks():
    if t.Type()==pcbnew.PCB_VIA_T or t.GetLayer()!=L: continue
    w=max(1,round(t.GetWidth()/1e6*s)); a,e=M(t.GetStart()),M(t.GetEnd()); sup=t.GetWidth()>=290000 or t.GetNetname()=='GND'
    if t.Type()==pcbnew.PCB_ARC_T:
        o=M(t.GetCenter()); r=math.dist(o,a); A=math.atan2(a[1]-o[1],a[0]-o[0]); D=t.GetAngle().AsRadians(); n=8; pts=[(o[0]+r*math.cos(A+D*i/n),o[1]+r*math.sin(A+D*i/n)) for i in range(n+1)]; d.line(pts,fill=(110,114,124) if sup else (90,220,120),width=w)
    else:
        dx,dy=abs(a[0]-e[0]),abs(a[1]-e[1]); d.line((a,e),fill=(110,114,124) if sup else ((90,150,255) if min(dx,dy)<.02*max(dx,dy,1e-9) or max(dx,dy)<.5 else (255,90,80)),width=w)
im.save(sys.argv[8])
