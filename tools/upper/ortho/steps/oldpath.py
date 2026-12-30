# RESULT file with every unit on its old course: the board drawn again from it must stay connected
import sys
w=open(sys.argv[2],'w'); i=0
for l in open(sys.argv[1]):
    if l.startswith('N '):
        t=l.split(); k=int(t[10]); q=[t[11+3*j:14+3*j] for j in range(k)]; o=[q[0]]
        for z in q[1:]:
            if z[0]!=o[-1][0] or abs(float(z[1])-float(o[-1][1]))+abs(float(z[2])-float(o[-1][2]))>.0006: o.append(z)
        w.write('%d 1 %d %s\n'%(i,len(o),' '.join(' '.join(z) for z in o))); i+=1
