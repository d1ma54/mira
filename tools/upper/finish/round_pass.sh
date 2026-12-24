#!/bin/bash
# round_pass.sh BASE TRY SHRINK.json : one pass of round_corners.py on a copy of BASE, DRC, then bends near an error get half
# the radius (1 -> 0.5 -> 0.25 -> sharp). TRY needs its .kicad_pro/.kicad_dru beside it. Repeat until "errors 0".
D=$(dirname $(readlink -f $0)); [ -f $3 ] || echo '{}' > $3; cp $1 $2
/usr/bin/python3 $D/../round_corners.py $2 $3 2>&1 | grep bends; $D/check.sh $2 ${2%.kicad_pcb}_drc.json 2>&1 | head -1 | cut -c1-200
python3 - ${2%.kicad_pcb}_drc.json $2.bends.json $3 <<'P'
import json,sys,math
v=[x for x in json.load(open(sys.argv[1]))['violations'] if x['severity']=='error']; B=json.load(open(sys.argv[2])); sh=json.load(open(sys.argv[3])); hit=set()
for x in v:
    c=[]
    for i in x['items']:
        p=(i['pos']['x'],i['pos']['y']); L=i['description']
        c+=[(math.dist(p,(q['x'],q['y'])),q['k']) for q in B if q['layer'] in L]
    c.sort(); hit|={k for d,k in c[:2] if d<1.5}
for k in hit: f=sh.get(k,1.0); sh[k]=0 if f<=.25 else f/2
json.dump(sh,open(sys.argv[3],'w')); print('bends made smaller',len(hit))
P
