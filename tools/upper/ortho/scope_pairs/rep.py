# rep.py DUMP RES : per pair, apart by segment
import json,sys,math
o,r=sys.argv[1:3]; J=json.load(open(o+'.json'))['units']; R=[l.split() for l in open(r)]
P=[[(int(q[3+3*k]),float(q[4+3*k]),float(q[5+3*k])) for k in range(int(q[2]))] for q in R]
def sd(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]; L=dx*dx+dy*dy; t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/L)) if L else 0; return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)
T=[0,0]
for l in open(o+'.bands'):
    z=l.split(); u,v=int(z[0]),int(z[1]); out=[]
    for a,m in ((u,v),(v,u)):
        t=f=0
        for x,y in zip(P[a],P[a][1:]):
            if x[0]!=y[0]: continue
            L=math.dist(x[1:],y[1:]); n=max(1,round(L/.1))
            for k in range(n):
                q=(x[1]+(y[1]-x[1])*(k+.5)/n,x[2]+(y[2]-x[2])*(k+.5)/n); t+=L/n
                if not any(c[0]==d[0]==x[0] and sd(q,c[1:],d[1:])<.41 for c,d in zip(P[m],P[m][1:])): f+=L/n
        out+=[t,f]; T[0]+=t; T[1]+=f
    print(J[u]['net'].split('/')[-1][:9],J[v]['net'].split('/')[-1][:9],'length %.0f/%.0f apart %.0f/%.0f'%(out[0],out[2],out[1],out[3]))
print('beside %.0f%% of %.0f'%(100-100*T[1]/T[0],T[0]))
