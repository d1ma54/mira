#!/bin/bash
# dump.sh BOARD OUT
O=~/Projects/mira-afe/tools/upper/ortho
python3 ./dump2.py $1 $2 --fixed RESET_N,I2C_SCL,I2C_SDA --new "$(python3 -c "import json;print(json.load(open('$1.pair'))['new'])")" 2>&1 | grep -v "Debug\|GetWidth\|leak"
python3 - $1 $2 <<'P'
import json,sys,re
J=json.load(open(sys.argv[2]+'.json'))['units']; M=json.load(open(sys.argv[1]+'.pair'))['mates']; at={}
for i,u in enumerate(J): at.setdefault(u['net'],[]).append(i)
with open(sys.argv[2]+'.mates','w') as f:
    for p,n in M:
        for i in at[p]:
            for j in at[n]: print(i,j,file=f); print(j,i,file=f)
open(sys.argv[2]+'.new','w').write(' '.join(str(i) for i,u in enumerate(J) if u.get('new')))
fz=[i for i,u in enumerate(J) if re.search(r'DAC_|CLK|SCLK',u['net'].split('/')[-1]) and not u.get('new')]
open(sys.argv[2]+'.frz','w').write(' '.join(map(str,fz))); print('units',len(J),'new',sum(1 for u in J if u.get('new')),'frozen',len(fz))
P
