# carry.py O_OLD R_OLD O_NEW OUT : the result of an earlier run for the units that are the same (net and both ends)
import json,sys
def rd(o): J=json.load(open(o+'.json'))['units']; N=[l.split() for l in open(o) if l.startswith('N ')]; return [(u['net'],*n[4:10]) for u,n in zip(J,N)]
a,c=rd(sys.argv[1]),rd(sys.argv[3]); R={k:l.split() for k,l in zip(a,open(sys.argv[2]))}; n=0
import subprocess; subprocess.run(['python3','oldpath.py',sys.argv[3],sys.argv[4]+'.old']); OLD=[l.replace(' 1 ',' 0 ',1) for l in open(sys.argv[4]+'.old')]
with open(sys.argv[4],'w') as f:
    for i,k in enumerate(c):
        if k in R and R[k][1]=='1': f.write(' '.join([str(i)]+R[k][1:])+'\n'); n+=1
        else: f.write(OLD[i])
print('carried',n,'of',len(c)); [print('  new unit',i,k) for i,k in enumerate(c) if k not in R]
