import pcbnew,sys,math
from PIL import Image,ImageDraw
b=pcbnew.LoadBoard(sys.argv[1]); x0,y0,x1,y1,s=20,24,154,54,14; mm=pcbnew.ToMM
P={(f.GetReference(),p.GetNumber()):p.GetNetname() for f in b.GetFootprints() for p in f.Pads()}; C={}
col=['#e6194b','#3cb44b','#4363d8','#f58231','#911eb4','#008080','#9a6324','#000000']
for a in (4,5):
    for k in range(8):
        for j in (14,15): C[P[(f'R{a}{j+6*k}','2')]]=col[k]
im=Image.new('RGB',((x1-x0)*s,(y1-y0)*s),'white'); d=ImageDraw.Draw(im); M=lambda v:((mm(v.x)-x0)*s,(mm(v.y)-y0)*s)
for f in b.GetFootprints():
    for p in f.Pads():
        q=p.GetBoundingBox(); d.rectangle((*M(q.GetPosition()),*M(q.GetEnd())),fill=C.get(p.GetNetname(),'#dddddd'))
for t in b.GetTracks():
    c=C.get(t.GetNetname())
    if not c: continue
    if t.Type()==pcbnew.PCB_VIA_T: p=M(t.GetPosition()); d.ellipse((p[0]-3,p[1]-3,p[0]+3,p[1]+3),outline=c)
    elif t.Type()==pcbnew.PCB_ARC_T: d.line((M(t.GetStart()),M(t.GetMid()),M(t.GetEnd())),fill=c,width=2)
    else: d.line((M(t.GetStart()),M(t.GetEnd())),fill=c,width=2)
im.save(sys.argv[2])
