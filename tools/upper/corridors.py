#!/usr/bin/env python3
"""corridors.py board out.json : corridor map of the AFE upper zone (step 6.0.1).
Vertical cuts every STEP mm in x. Capacity per layer: free runs of a 0.1 mm track centreline along the cut,
y Y0..Y1, at 0.25 mm from foreign copper and 0.4 mm from through vias; tracks per run = floor(R/0.3)+1.
Reserved (closed on all layers): FPGA body (BGA fan-out, power vias in balls), AD9637 exposed pads (thermal vias).
Load: a signal net crosses a cut when its pads / lane ends (y < 52.4 or the lane ends at y 44.6) lie on both sides in x.
GND and power rails are not counted (planes)."""
import sys,json,re,collections,pcbnew
sys.path.insert(0,'/home/dima54/Projects/mira-sandbox/work/restart/s3'); import geo
mm=pcbnew.ToMM; MM=pcbnew.FromMM
G=geo.Board(sys.argv[1]); b=G.b
Y0,Y1,STEP=30.3,44.6,1.0
LAY={'F':pcbnew.F_Cu,'In1':pcbnew.In1_Cu,'In4':pcbnew.In4_Cu,'In6':pcbnew.In6_Cu,'B':pcbnew.B_Cu}
thr=[(mm(t.GetPosition().x),mm(t.GetPosition().y)) for t in b.GetTracks() if t.Type()==pcbnew.PCB_VIA_T and t.GetViaType()==pcbnew.VIATYPE_THROUGH]
res=[]
U=b.FindFootprintByReference('U201'); ux,uy=mm(U.GetPosition().x),mm(U.GetPosition().y)
res.append(('FPGA',ux-7.1,ux+7.1,uy-7.1,uy+7.1))
for r in ('U401','U501'):
    f=b.FindFootprintByReference(r); ep=max(f.Pads(),key=lambda p:p.GetSize().x*p.GetSize().y); bb=ep.GetBoundingBox()
    res.append((r+' EP',mm(bb.GetLeft()),mm(bb.GetRight()),mm(bb.GetTop()),mm(bb.GetBottom())))
def reserved(x,y): return any(x0-0.25<=x<=x1+0.25 and y0-0.25<=y<=y1+0.25 for _,x0,x1,y0,y1 in res)
def okpt(x,y,L):
    if reserved(x,y): return False
    if any((x-vx)**2+(y-vy)**2<(0.25+0.4)**2 for vx,vy in thr): return False   # via radius 0.25 + 0.35 + half track 0.05
    return G.free(x,y,'~',0.25,[L])
def capacity(x,L):
    runs=[];cur=None;n=int((Y1-Y0)/0.025)
    for k in range(n+1):
        y=Y0+k*0.025
        if okpt(x,y,L): cur=(cur[0],y) if cur else (y,y)
        elif cur: runs.append(cur); cur=None
    if cur: runs.append(cur)
    return sum(int((b2-a)/0.3+1e-9)+1 for a,b2 in runs),runs
# loads
POWER=re.compile(r'^(GND|[+-]\d|\+\d|.*V\dGND\)?$|/Precise ADCs/AVCC)')
def group(n):
    s=n.split('/')[-1]
    for k,r in (('DAC_CLK/BLEED/CONN',r'^(DAC_CLK|BLEED|CONN)\d'),('I_SLOW',r'^I_SLOW'),('DAC bus',r'^DAC_[AB]\d'),('LVDS',r'^S[AB]_(D[PN]|DCO|FCO|CLK_)'),
                ('AD9637 SPI',r'^S[AB]_(SCLK|SDIO|CSB|PDWN|SYNC)'),('AD7606B',r'^P[AB]_'),('chain',r'^SR[LR]_'),('slot',r'^(TX|RX|LINK|TRIG|SLOT|I2C|RESET)'),
                ('scope out',r'K1.slash.A2'),('reference',r'U[45]02[AB]--')):
        if re.search(r,s): return k
    return 'local'
pts=collections.defaultdict(list)
for f in b.GetFootprints():
    for p in f.Pads():
        n=p.GetNetname(); y=mm(p.GetPosition().y)
        if p.GetNumber() and n and not POWER.match(n) and not n.startswith('unconnected') and y<52.4: pts[n].append(mm(p.GetPosition().x))
for t in b.GetTracks():
    if t.Type()==pcbnew.PCB_VIA_T: continue
    for q in (t.GetStart(),t.GetEnd()):
        if abs(mm(q.y)-44.6)<0.005: pts[t.GetNetname()].append(mm(q.x))
out={'reserved':res,'cuts':[]}
x=22.0
while x<=152.0+1e-9:
    cap={k:capacity(x,L)[0] for k,L in LAY.items()}
    load=collections.Counter()
    for n,xs in pts.items():
        if len(xs)>1 and min(xs)<x<max(xs): load[group(n)]+=1
    out['cuts'].append({'x':round(x,2),'cap':cap,'load':dict(load),'load_total':sum(load.values())})
    x+=STEP
json.dump(out,open(sys.argv[2],'w'),ensure_ascii=False,indent=0)
for c in out['cuts']:
    print('%6.1f cap F%3d In1%3d In4%3d In6%3d B%3d | load %3d %s'%(c['x'],c['cap']['F'],c['cap']['In1'],c['cap']['In4'],c['cap']['In6'],c['cap']['B'],c['load_total'],
          ' '.join('%s:%d'%(k[:10],v) for k,v in sorted(c['load'].items(),key=lambda kv:-kv[1]))))
