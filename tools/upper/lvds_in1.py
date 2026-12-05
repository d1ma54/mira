#!/usr/bin/env python3
"""lvds_in1.py board left : LVDS pairs of a scope ADC -> FPGA on In1, coupled 0.09 / 0.10 mm (about 100 ohm), step 6.2 (redo).
Each pair is drawn as a centreline; P and N are its offsets by -/+ 0.095 mm with mitred 45 deg corners.
Pairs that leave the FPGA on F run on F to two staggered microvia columns behind the In1 diagonals, then join the pair on In1."""
import sys,math,pcbnew
mm=pcbnew.ToMM; MM=pcbnew.FromMM
fn=sys.argv[1]; b=pcbnew.LoadBoard(fn); F,I1=pcbnew.F_Cu,pcbnew.In1_Cu
W=0.09; H=0.095            # track width, half of the centre spacing (gap 0.10)
def net(name):
    for n in b.GetNetsByName().values():
        if str(n.GetNetname()).split('/')[-1]==name: return n
    raise SystemExit('no net '+name)
def pad(ref,num): p=[q for q in b.FindFootprintByReference(ref).Pads() if q.GetNumber()==num][0]; return mm(p.GetPosition().x),mm(p.GetPosition().y)
def stub(name,layer,X0=79.33):
    n=net(name)
    for t in b.GetTracks():
        if t.Type()!=pcbnew.PCB_VIA_T and t.GetLayer()==layer and t.GetNetCode()==n.GetNetCode():
            for q in (t.GetStart(),t.GetEnd()):
                if abs(mm(q.x)-X0)<0.02: return mm(q.y)
    raise SystemExit('no stub '+name)
def track(pts,L,name,w=W):
    n=net(name)
    for (x1,y1),(x2,y2) in zip(pts,pts[1:]):
        if abs(x1-x2)+abs(y1-y2)<1e-6: continue
        t=pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(MM(x1),MM(y1))); t.SetEnd(pcbnew.VECTOR2I(MM(x2),MM(y2))); t.SetLayer(L); t.SetWidth(MM(w)); t.SetNet(n); b.Add(t)
def micro(x,y,name):
    v=pcbnew.PCB_VIA(b); v.SetViaType(pcbnew.VIATYPE_MICROVIA); v.SetLayerPair(F,I1); v.SetPosition(pcbnew.VECTOR2I(MM(x),MM(y))); v.SetWidth(F,MM(0.25)); v.SetDrill(MM(0.1)); v.SetNet(net(name)); b.Add(v)
def offset(pts,d):
    """polyline offset to the left of the direction of travel by d, mitred joins"""
    out=[]
    n=len(pts)
    def nrm(a,c):
        dx,dy=c[0]-a[0],c[1]-a[1]; L=math.hypot(dx,dy); return (-dy/L,dx/L)
    for i in range(n):
        if i==0: nx,ny=nrm(pts[0],pts[1]); out.append((pts[0][0]+nx*d,pts[0][1]+ny*d)); continue
        if i==n-1: nx,ny=nrm(pts[-2],pts[-1]); out.append((pts[-1][0]+nx*d,pts[-1][1]+ny*d)); continue
        n1=nrm(pts[i-1],pts[i]); n2=nrm(pts[i],pts[i+1]); mx,my=n1[0]+n2[0],n1[1]+n2[1]; L=math.hypot(mx,my); mx,my=mx/L,my/L
        k=d/(mx*n1[0]+my*n1[1]); out.append((pts[i][0]+mx*k,pts[i][1]+my*k))
    return out
ADC='U401'; XSPLIT=70.6; XM=69.45
# pins (P, N) of every pair at the ADC
pins={'D0':('34','33'),'D1':('32','31'),'D2':('30','29'),'D3':('28','27'),'FCO':('26','25'),'DCO':('24','23'),'D4':('22','21'),'D5':('20','19'),'D6':('18','17'),'D7':('16','15')}
def names(k): return ('SA_DP%s'%k[1],'SA_DN%s'%k[1]) if (k[0]=='D' and k[1:].isdigit()) else ('SA_%s_P'%k,'SA_%s_N'%k)
front=['D0','D1','D2','D3','FCO','DCO']; inner=['D4','D5','D6','D7','CLK']
# ---- front pairs: F stub -> microvia columns -> pair on In1
fl=[]
for k in front:
    p,n=names(k); fl+= [(stub(p,F),p),(stub(n,F),n)]
fl.sort()
ys=[y for y,_ in fl]
# SA_DP1 is 0.31 below SA_DN0 at the stub: step it 0.1 down on F first
adj={}
for i,(y,nm) in enumerate(fl):
    if i>0 and y-fl[i-1][0]<0.35: adj[nm]=y+0.1
col={}; prevx=None; prevy=None
for y,nm in fl:
    yy=adj.get(nm,y)
    x=75.35 if (prevx is None or yy-prevy>=0.45 or prevx==74.85) else 74.85   # columns between the JTAG pins (x 74.71 / 75.98, y 29.9)
    col[nm]=(x,yy); prevx,prevy=x,yy
XS=74.45
LEAD=0.2   # straight start of every pair, so the offsets begin exactly 0.19 apart
for k in front:
    p,n=names(k); (xp,yp),(xn,yn)=col[p],col[n]
    for nm,(xv,yv) in ((p,col[p]),(n,col[n])):
        y0=stub(nm,F); pts=[(79.33,y0)]+([(79.23,yv)] if abs(yv-y0)>1e-6 else [])+[(xv,yv)]
        track(pts,F,nm); micro(xv,yv,nm)
    yc=(yp+yn)/2
    for nm,(xv,yv),s in ((p,col[p],-1),(n,col[n],1)):
        yt=yc+s*H; dy=abs(yt-yv); track([(xv,yv),(XS+dy,yv),(XS,yt)],I1,nm)
    # centreline from (XS,yc)
    px,py=pad(ADC,pins[k][0]); nx_,ny_=pad(ADC,pins[k][1])
    if k=='D0':          # to the top pins from above: P (x 67.45) is the outer, upper line
        yt=31.9; c=[(XS,yc),(XS-LEAD,yc),(XS-LEAD-(yt-yc),yt),(68.4,yt)]
        P=offset(c,H); N=offset(c,-H)     # travel west: left = +y? check below
        up,dn=(P,N) if P[0][1]<N[0][1] else (N,P)
        vy=32.3
        track(up+[(px,up[-1][1]),(px,vy)],I1,p); micro(px,vy,p); track([(px,vy),(px,py)],F,p)
        track(dn+[(nx_,dn[-1][1]),(nx_,vy)],I1,n); micro(nx_,vy,n); track([(nx_,vy),(nx_,ny_)],F,n)
        continue
    yt=(py+ny_)/2; c=[(XS,yc),(XS-LEAD,yc),(XS-LEAD-(yt-yc),yt),(XSPLIT,yt)]
    A=offset(c,H); B=offset(c,-H); up,dn=(A,B) if A[0][1]<B[0][1] else (B,A)
    for nm,line,ypin,(xpin,_) in ((p,up,py,(px,py)),(n,dn,ny_,(nx_,ny_))):
        yl=line[-1][1]; d=abs(ypin-yl); xj=XSPLIT-d
        track(line+[(xj,ypin),(XM,ypin)],I1,nm); micro(XM,ypin,nm); track([(XM,ypin),(xpin,ypin)],F,nm)
# ---- inner pairs: In1 stub -> merge -> 45 deg down -> west
XMG=79.01
tgt={}
for k in ('D4','D5','D6'):
    py=pad(ADC,pins[k][0])[1]; ny_=pad(ADC,pins[k][1])[1]; tgt[k]=(py+ny_)/2
tgt['D7']=42.905; tgt['CLK']=43.845
for k in inner:
    p,n=(('SA_CLK_P','SA_CLK_N') if k=='CLK' else names(k))
    yp,yn=stub(p,I1),stub(n,I1); yc=(yp+yn)/2
    for nm,y0,s in ((p,yp,-1),(n,yn,1)):
        yt=yc+s*H; d=abs(yt-y0); track([(79.33,y0),(79.33-d,yt),(XMG,yt)],I1,nm)
    yt=tgt[k]; xc=XMG-LEAD-(yt-yc)
    if k in ('D4','D5','D6'):
        c=[(XMG,yc),(XMG-LEAD,yc),(xc,yt),(XSPLIT,yt)]; A=offset(c,H); B=offset(c,-H); up,dn=(A,B) if A[0][1]<B[0][1] else (B,A)
        px,py=pad(ADC,pins[k][0]); nx_,ny_=pad(ADC,pins[k][1])
        for nm,line,ypin,xpin in ((p,up,py,px),(n,dn,ny_,nx_)):
            yl=line[-1][1]; d=abs(ypin-yl); xj=XSPLIT-d
            track(line+[(xj,ypin),(XM,ypin)],I1,nm); micro(XM,ypin,nm); track([(XM,ypin),(xpin,ypin)],F,nm)
    elif k=='D7':        # bottom pins from below: N (x 67.45) is the outer, lower line
        c=[(XMG,yc),(XMG-LEAD,yc),(xc,yt),(68.4,yt)]; A=offset(c,H); B=offset(c,-H); up,dn=(A,B) if A[0][1]<B[0][1] else (B,A)
        px,py=pad(ADC,pins[k][0]); nx_,ny_=pad(ADC,pins[k][1]); vy=42.6
        track(up+[(px,up[-1][1]),(px,vy)],I1,p); micro(px,vy,p); track([(px,vy),(px,py)],F,p)
        track(dn+[(nx_,dn[-1][1]),(nx_,vy)],I1,n); micro(nx_,vy,n); track([(nx_,vy),(nx_,ny_)],F,n)
    else:                # clock: P straight into C480 pad 1, N steps down to C481 pad 1
        c=[(XMG,yc),(XMG-LEAD,yc),(xc,yt),(66.6,yt)]; A=offset(c,H); B=offset(c,-H); up,dn=(A,B) if A[0][1]<B[0][1] else (B,A)
        x1,y1=pad('C480','1'); x2,y2=pad('C481','1')
        track(up+[(x1,up[-1][1])]+([(x1,y1)] if abs(up[-1][1]-y1)>1e-4 else []),I1,p); micro(x1,y1,p)
        yl=dn[-1][1]; track(dn+[(66.6-(y2-yl),y2),(x2,y2)],I1,n); micro(x2,y2,n)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn); print('saved')
