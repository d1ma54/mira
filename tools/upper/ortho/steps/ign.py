import json,re,sys,subprocess
def rd(o):
    N=[tuple(l.split()[1:]) for l in open(o) if l.startswith('N ')]; J=json.load(open(o+'.json'))['units']; nu=[i for i,u in enumerate(J) if u.get('new')]; open(o+'.new','w').write(' '.join(map(str,nu))); bad={int(l.split()[0]):int(l.split()[1]) for l in subprocess.run(['./ortho',o,'/dev/null','0','1'],capture_output=True,text=True,env=dict(NEWU=o+'.new')).stdout.splitlines()}
    return N,J,bad
N1,J1,b1=rd(sys.argv[1]); N3,J3,b3=rd(sys.argv[2]); k=lambda N,J,i:(J[i]['net'],)+tuple(sorted(N[i][3:]))
K={k(N1,J1,i):c for i,c in b1.items()}; ig=[i for i,c in b3.items() if K.get(k(N3,J3,i))==c]
open(sys.argv[3],'w').write(' '.join(map(str,ig))); print(len(b1),'odd in the base;','ignored',[J3[i]['net'].split('/')[-1] for i in ig]); print('to lay',len(b3)-len(ig),[(i,J3[i]['net'].split('/')[-1]) for i in b3 if i not in ig])
