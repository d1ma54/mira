#!/usr/bin/env python3
"""boot_3012.py IN OUT : section 2 "FPGA start" redrawn (30.12.2026, asked by the project manager: the same demands as in section 1).
Programming connector J201 back at the card edge (the edge went up 5 mm on 08.12 and the part stayed), its resistors under its pins, pull-ups in one row
over the FPGA, slot-number resistors and C259 at the memory U219, C240 at the flash; RESET_N, I2C_SCL, I2C_SDA side by side on In4; clean 2.5 V in two
straight branches; supplies through the pad centres in one width; R232-R234 1k as in the schematic. Then: drops_silk.py with OUT.args, zone fill, DRC."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lay; from lay import *
b=load(sys.argv[1]); G,V3,F,B,I1,I4,I6='GND','+3V3','F.Cu','B.Cu','In1.Cu','In4.Cu','In6.Cu'
JT=lambda s:'Net-(J201-%s)'%s; CF=lambda s:'Net-(U201G-%s)'%s; RST,SDA,SCL='RESET_N','I2C_SDA','I2C_SCL'; IDS=['SLOT_ID0','SLOT_ID1','SLOT_ID2']; A25='Net-(C210-Pad1)'
def rip(net,cond=lambda t:True):
    for t in list(b.GetTracks()):
        if short(t.GetNetname())==net and cond(t): off(t)
inb=lambda x0,y0,x1,y1:(lambda t:all(x0<=q[0]<=x1 and y0<=q[1]<=y1 for q in (P(t.GetStart()),P(t.GetEnd()))))
BB=(78,24,97,41)
PCK,PSD,PCV='Net-(U201F-PL23C{slash}PCLKT7_0)','PB_SDI','PB_CONVST'; D7=CF('PB4A{slash}D7_IO7')
for n in (RST,SDA,SCL,JT('TDI'),JT('TDO'),JT('TMS'),JT('TCK'),CF('CFG_1'),CF('INITN'),CF('DONE'),A25,'Net-(Y201-OUT)'): rip(n)
rip(G,lambda t:inb(68.9,29.5,81,36)(t) and not(t.Type()==VT and t.IsOnLayer(0)))
rip(V3,inb(69,30.3,76.3,37)); rip(V3,lambda t:t.Type()!=VT and L(t.GetLayer())==I6 and inb(75,35,84.9,37.5)(t))
rip(IDS[0],inb(70,33,81.1,40.1)); rip(IDS[1],inb(70,33,76,38.3)); rip(IDS[2],lambda t:inb(70,33,78.4,38.3)(t) and L(t.GetLayer()) in (B,I6)); rip(IDS[1],lambda t:t.Type()!=VT and inb(71,38.1,78.7,38.3)(t))
for q in ((84.175,26.95),(86.575,27.5)): novia(V3,q)
rip(V3,inb(84,26.9,87,28.6))
# --- connector back at the edge (the edge went up 5 mm on 08.12, the part did not)
shift('J201',0,24.89-29.9)
# --- parts
def two(r,x,y,a,up):                     # up = number of the upper pad
    place(r,x,y,a)
    if at(f'{r}.{up}')[1]>at(f'{r}.{3-up}')[1]: place(r,x,y,(a+180)%360)
for r,x in (('R202',84.15),('R201',84.95),('R203',85.9),('R204',86.7)): place(r,x,28.28)
for r,x in (('R213',74.71),('R212',75.98),('R211',77.25)): two(r,x,26.3,90,2)
two('R214',73.44,26.3,90,1)
place('R235',76.30,33.25); place('R236',76.30,34.05)
for r,y in (('R232',35.35),('R233',34.55),('R234',33.75)): place(r,70.25,y)
two('C259',74.6625,36.345,90,1)
two('C240',103.575,39.375,90,2); assert abs(at('C240.2')[1]-39.055)<.002
rip(G,lambda t:inb(103.5,38.5,106.5,39.5)(t) and not(t.Type()==VT and t.IsOnLayer(0)))
rip(V3,inb(102.1,38.1,104.3,39.2)); rip(V3,lambda t:t.Type()!=VT and L(t.GetLayer())==I6 and inb(103.4,36.85,104.3,38.2)(t))
rip(PCV,lambda t:L(t.GetLayer())==B and t.Type()!=VT and inb(94.4,38.1,106.2,40)(t))
# --- local lines
for r,n,k,p in (('R213','TDO',4,2),('R212','TDI',5,2),('R211','TMS',6,2),('R214','TCK',3,1)): track(JT(n),B,['J201.%d'%k,f'{r}.{p}'],.1)
yb=at('R212.1')[1]; track(V3,B,['R211.1','R213.1',(74.71,27.8)],.32,(.32,)); fvia(V3,(74.71,27.8),.5)
track(G,B,['R214.2',(72.17,yb),'J201.2'],.32,.6)
track(V3,B,['J201.1',(70.9,27.8)],.32); fvia(V3,(70.9,27.8),.5); track(V3,B,[(70.9,27.8),(70.9,28.5),(69.93,29.47),'R232.1'],.32,(.8,.8))
yc=at('C259.1')[1]; track(V3,B,['C259.1','U219.8'],.2); track(V3,B,['C259.1',(75.98,yc),'R235.1'],.32,.6); micro(V3,at('C259.1')); track(V3,I6,['C259.1',(83.6,yc),(83.6,37.4),(84.825,37.4)],.32,.65)
track(G,B,['U219.4',(71.7375,33.31),(72.15,32.9)],.2,.5); fvia(G,(72.15,32.9),.4)
track(G,B,['C259.2',(74.335,36.665),(73.55,37.45)],.32,.6); fvia(G,(73.55,37.45),.4)
for r,y in (('R202',26.88),): p=at(r+'.1'); fvia(V3,(p[0],y),.8); track(V3,B,[(p[0],y),p],.32)
track(V3,B,['R202.1','R204.1'],.32)
micro(G,at('U219.7')); track(G,I6,['U219.7',(73.8,34.55),(72.15,32.9)],.1,.4)
rip(V3,lambda t:t.Type()!=VT and L(t.GetLayer())==I6 and inb(103.5,30.8,103.65,38.3)(t)); track(V3,I6,[(103.575,30.85),(103.575,38.25)],.32); micro(V3,(103.575,38.25)); track(V3,B,[(103.575,38.25),'C240.2'],.32); track(V3,B,['C240.2','U202.8'],.32); track(G,B,['C240.1',(103.575,39.9),(102.975,40.5),(102.25,40.5)],.32,.3)
# slot number: straight pin 2, the other two mirrored
track(IDS[0],B,['R232.2',(at('R232.2')[0]+.3,35.35),(at('R232.2')[0]+.6,35.05),'U219.1'],.1,.2); track(IDS[1],B,['R233.2','U219.2'],.1); track(IDS[2],B,['R234.2',(at('R234.2')[0]+.3,33.75),(at('R234.2')[0]+.6,34.05),'U219.3'],.1,.2)
micro(IDS[1],at('U219.2')); micro(IDS[2],at('U219.3'))
def lk(l): return {'F':'F.Cu','B':'B.Cu'}.get(l,l+'.Cu')
def lay_path(net,path,w,rmax=.8,thro=.4,w2=None):
    seg=[path[0]]
    def flush(s):
        if len(s)<2: return
        pts=[q[:2] for q in s]; R=[]
        for i in range(1,len(pts)-1):
            a,c,d=pts[i-1],pts[i],pts[i+1]; th=math.pi-abs((math.atan2(d[1]-c[1],d[0]-c[0])-math.atan2(c[1]-a[1],c[0]-a[0])+math.pi)%(2*math.pi)-math.pi); m=min(math.dist(a,c)/(2 if i>1 else 1),math.dist(c,d)/(2 if i<len(pts)-2 else 1))
            R.append(max(.05,min(rmax,m*math.tan(th/2)*.98)))
        track(net,lk(s[0][2]),pts,w,R)
    for u,v in zip(path,path[1:]):
        if u[2]!=v[2]:
            flush(seg); s={u[2],v[2]}
            (micro(net,u[:2],True) if s=={'F','In1'} else micro(net,u[:2]) if s=={'B','In6'} else fvia(net,u[:2],thro)); seg=[v]
        else: seg.append(v)
    flush(seg)
def man(net,path,w,**k): lay_path(net,path,w,**k)
Q=lambda p,l:(*at(p),l)
def one(net,l,pts,w=.1,**k): man(net,[(*(at(p) if isinstance(p,str) else p),l) for p in pts],w,**k)
def blockA():
    for r,n in (('R203','INITN'),('R204','DONE'),('R201','CFG_1')): fvia(CF(n),at(r+'.2'),.4)
    fvia(RST,at('R202.2'),.4); micro(CF('DONE'),(86.425,33.4),True); micro(CF('CFG_1'),(85.625,33.4),True); micro(JT('TDO'),(85.625,35.0),True)
    one(CF('INITN'),'F',['R203.2',(85.9,31.275),(86.425,31.8)])
    one(RST,'F',['R202.2',(84.15,29.875),(86.1,31.825),(86.1,32.275),(86.425,32.6)])
    one(CF('DONE'),'In1',['R204.2',(86.7,33.125),(86.425,33.4)])
    one(CF('CFG_1'),'In1',['R201.2',(84.95,28.75),(85.625,29.425),(85.625,33.4)])
    one(JT('TDO'),'In1',['J201.4',(77.73,27.91),(85.4,27.91),(85.4,28.77),(86.05,29.42),(86.05,34.575),(85.625,35.0)])
    one(JT('TMS'),'F',['J201.6',(77.55,24.89),(82.89,30.23),(83.31,30.23),(84.825,31.745),(84.825,31.8)])
    one(JT('TDI'),'F',['J201.5',(75.98,24.965),(81.48,30.465),(83.257,30.465),(84.495,31.703),(84.495,32.27),(84.825,32.6)])
    man(JT('TCK'),[Q('J201.3','In1'),(77.67,29.12,'In1'),(82.82,29.12,'In1'),(85.05,31.35,'In1'),(85.05,31.35,'F'),(85.5,31.8,'F'),(85.625,31.8,'F')],.1)
def par(C,d):
    """polyline C moved by d to the left of its direction (screen: + = up/right when going right/down)"""
    from math import hypot
    L_=[]
    for p,q in zip(C,C[1:]):
        n=hypot(q[0]-p[0],q[1]-p[1]); u=((q[0]-p[0])/n,(q[1]-p[1])/n); L_.append(((p[0]+u[1]*d,p[1]-u[0]*d),u))
    out=[L_[0][0]]
    for (p,u),(q,v) in zip(L_,L_[1:]):
        k=u[0]*v[1]-u[1]*v[0]; t=((q[0]-p[0])*v[1]-(q[1]-p[1])*v[0])/k; out.append((round(p[0]+u[0]*t,4),round(p[1]+u[1]*t,4)))
    p,u=L_[-1]; e=C[-1]; out.append((round(e[0]+u[1]*d,4),round(e[1]-u[0]*d,4))); return out
def blockB():
    """slot lines side by side on In4: RESET, SCL, SDA"""
    LC=[(87.9,27.65),(92.9,27.65),(106.4,41.15),(110.55,41.15),(111.0,41.6),(111.0,43.0),(110.35,43.65),(110.35,45.3),(120.55,55.5),(120.55,84.5)]
    m=par(LC,0.); r=par(LC,.3); d=par(LC,-.3)
    R4=lambda pts:[(*q,'In4') for q in pts]
    fvia(SCL,(121.25,85.2),.4); fvia(SDA,(120.4,85.2),.4); fvia(SCL,(87.225,32.6),.4); fvia(SDA,(88.025,32.6),.4)
    man(SCL,R4([(87.225,32.6),(87.225,28.275),(87.85,27.65)]+m[1:-1]+[(120.55,84.5),(121.25,85.2)]),.1)
    man(SDA,R4([(88.025,32.6),(87.55,32.125),(87.55,28.56),(88.16,27.95)]+d[1:-1]+[(120.25,85.05),(120.4,85.2)]),.1)
    yr=85.0
    fvia(RST,(124.65,yr),.4); man(RST,R4([at('R202.2'),(84.8,27.95),(86.75,27.95),(87.35,27.35)]+r[1:-1]+[(120.85,60.0),(122.75,61.9),(122.75,78.1),(124.65,80.0),(124.65,yr)]),.1)
    for n,q,k in ((RST,(124.65,yr),258),(SCL,(121.25,85.2),254),(SDA,(120.4,85.2),253)): man(n,[(*q,'B'),(*at('J101.%d'%k),'B')],.1)
    man(SDA,[(*at('U219.5'),'In6'),(74.9625,33.25,'In6'),(*at('R235.2'),'In6')],.1); man(SDA,[(*at('R235.2'),'In6'),(78.47,31.4,'In6'),(86.825,31.4,'In6'),(88.025,32.6,'In6')],.1)
    man(SCL,[(*at('U219.6'),'In6'),(*at('R236.2'),'In6')],.1); man(SCL,[(*at('R236.2'),'In6'),(78.07,32.6,'In6'),(87.225,32.6,'In6')],.1); micro(SDA,at('R235.2')); micro(SCL,at('R236.2'))
    for n,p in ((SDA,'U219.5'),(SCL,'U219.6')): micro(n,at(p))
def blockC():
    """slot numbers at the memory, clean 2.5 V, clock 25 MHz with the generator"""
    one(IDS[1],'In6',['U219.2',(71.7375,36.3975),(73.54,38.2),(78.6679,38.2)]); one(IDS[2],'In6',['U219.3',(71.95,34.05),(72.2,34.3),(72.2,35.46),(73.69,36.95),(77.95,36.95),(78.3464,37.3464)]); one(IDS[0],'B',['R232.2',(73.17,37.95),(78.9,37.95),(81.0036,40.0536)])
    track(A25,B,['FB201.2','C210.1'],.64)
    track(A25,B,['C210.1',(82.86,25.14),(82.86,29.2686)],.32,.8); track(A25,B,[(82.86,29.2686),(82.86,29.6)],.32); one(A25,'B',[(82.86,29.6),(82.86,31.4),(81.47,32.79),(81.47,35.645),'C211.1'],.32); track(A25,B,[(82.86,29.6),(83.0943,29.8343)],.32); one(A25,'B',[(83.0943,29.8343),(86.3,33.04),(86.3,34.075),'C212.1'],.32); [fvia(A25,at(p),.4) for p in ('C211.1','C212.1')]
    one('Net-(Y201-OUT)','F',['R221.1','Y201.3'],.16)
    man(PCV,[(94.53,39.35,'B'),(94.78,39.6,'B'),(103.03,39.6,'B'),(103.03,39.6,'In6'),(104.7,39.6,'In6'),(104.7,39.6,'B'),(106.1,38.2,'B')],.1)

blockA(); blockB(); blockC()
# --- corners that stayed sharp
s,d=.7728,.3314; X,Y,h=82.86,29.6,2**.5
track(A25,B,[(X,Y+s),(X,Y),(X+s/h,Y+s/h)],.32,.32); track(A25,B,[(X,Y-d),(X,Y),(83.0943,29.8343)],.32,.79995)
cut(IDS[1],79,38.3,82.1,41.1,I6); track(IDS[1],I6,[(79.0214,38.3464),(81.675,41.0),(82.025,41.0)],.1,.6)
cut(PCK,92.7,36.5,94,37.5,F); track(PCK,F,[(92.825,36.6),(93.125,36.6),(93.925,37.4)],.16,.5)
# --- after the second look of an observer: lines of the flash at 45 degrees and without spare steps, supplies of the pull-ups into the pads
CS,Q1,Q2,Q3,Q0=[CF(x) for x in ('PB15A{slash}HOLDN_DI_BUSY_CSSPIN_CEN','PB11A{slash}D1_MISO_IO1','PB9B{slash}D2_IO2','PB9A{slash}D3_IO3','PB11B{slash}D0_MOSI_IO0')]
W=lambda net,l:rip(net,lambda t:t.Type()!=VT and L(t.GetLayer())==l)
for n,p,y,r in ((CS,(87.225,34.2),34.2,'R206.2'),(Q2,(88.025,35.0),35.0,'R209.2')): W(n,B); track(n,B,[p,(92.1,y),(93.15,y-1.05),r],.1,.8)
W(Q3,B); track(Q3,B,[(88.425,33.8),(88.825,33.4),(92.1,33.4),(93.15,32.35),'R210.2'],.1,(.4,.8,.8))
W(Q1,I6); track(Q1,I6,['R208.2',(95.0,30.79),(95.0,35.985),'U202.2'],.1,.8); W(Q3,I6); track(Q3,I6,['R210.2',(100.935,37.785),'U202.7'],.1,.8)
rip(Q0,lambda t:L(t.GetLayer()) in (F,I1) and not(t.Type()==VT and t.IsOnLayer(b.GetLayerID(B)))); micro(Q0,at('U201.T8'),True); track(Q0,I1,['U201.T8',(87.225,30.8),(88.375,29.65)],.1,.8)
rip(D7,lambda t:L(t.GetLayer()) in (B,I6) and not(t.Type()==VT and t.IsOnLayer(0))); track(D7,B,[(90.525,28.45),(93.675,25.3),'R223.2'],.1)
cut(V3,96.0,33.0,98.9,33.94,B); rip(V3,lambda t:t.Type()!=VT and L(t.GetLayer())==B and inb(96.1,32.0,99,34)(t)); novia(V3,(98.8,32.45),(97.9,30.29)); rip(V3,inb(97.0,30.2,98,30.4))
rip(V3,lambda t:t.Type()==ARC and L(t.GetLayer())==B and inb(95.8,31.7,96.95,34)(t)); track(V3,B,[(95.84,31.79),(96.14,31.79),'R210.1'],.32,.3); track(V3,B,['R210.1','R209.1'],.32); fvia(V3,at('R210.1'),.4); fvia(V3,at('R207.1'),.4)
# 2.5 V comes straight into C214 and goes on through C213 to the bead
rip('+2V5',lambda t:t.Type()!=VT and L(t.GetLayer())==I4 and inb(54,28.5,80.5,30.2)(t)); track('+2V5',I4,[(54.4,30.1),(77.3,30.1),'C214.1'],.32,.8); fvia('+2V5',at('C214.1'),.4)
# slot number 1 stays on In4 all the way, slot number 2 goes straight in the room it leaves
rip(IDS[0],lambda t:t.Type()!=VT and L(t.GetLayer())==I4 and inb(86.3,45.6,94,86.4)(t)); rip(IDS[0],lambda t:t.Type()!=VT and L(t.GetLayer())==I4 and inb(93.4,86.2,121,86.4)(t)); track(IDS[0],I4,[(86.785,45.649),(86.785,82.185),(90.05,85.45),(93.05,85.45),(93.9,86.3),(120.876,86.3)],.1,.8)
low=lambda t:max(t.GetStart().y,t.GetEnd().y)>41.05e6
rip(IDS[1],lambda t:low(t) and not(t.Type()==VT and near(P(t.GetPosition()),(82.025,41.0)))); rip(IDS[1],lambda t:t.Type()!=VT and L(t.GetLayer())==B and inb(82,40.9,82.6,41.1)(t))
track(IDS[1],I4,[(82.025,41.0),(82.025,43.45),(80.975,44.5),(80.975,67.8),(85.975,72.8),(85.975,81.15),(85.525,81.6),(85.525,84.4),(86.985,85.86),(92.95,85.86),(93.74,86.65),(121.5,86.65),(122.95,85.2)],.1,(.8,.8,.8,.8,.4,.4,.8,.5,.8,.8,.8)); fvia(IDS[1],(122.95,85.2),.4); track(IDS[1],B,[(122.95,85.2),'J101.256'],.1)
rip(IDS[2],lambda t:t.Type()!=VT and L(t.GetLayer())==I6 and P(t.GetStart())[1]>41.75 and P(t.GetEnd())[1]>41.75); track(IDS[2],I6,[(82.825,41.8),(86.78,45.755),(86.78,81.75),(90.78,85.75),(92.9,85.75),(93.75,86.6),(123.8,86.6)],.1,.8)
# --- slot number 1k: during configuration the ECP5 pulls its pins down with up to 150 uA, 10k left 1.8 V, 1k leaves 3.15 V
for r in ('R232','R233','R234'):
    f=fp(r); assert f.GetValue()=='10k'; f.SetValue('1k'); q=[x for x in f.GetFields() if x.GetText()=='C473048']; assert len(q)==1; q[0].SetText('C270365')
# --- J201: its drawing beyond the card edge goes from the silkscreen, the name comes onto the card
f=fp('J201')
for x in list(f.GraphicalItems()):
    if x.GetLayer()==pcbnew.F_SilkS and x.GetClass()=='PCB_SHAPE' and min(x.GetStart().y,x.GetEnd().y)<23.5e6: f.Remove(x); KEEP.append(x)
f.Reference().SetPosition(V((68.3,24.89)))
done(sys.argv[2])
