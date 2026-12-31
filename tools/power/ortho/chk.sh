#!/bin/bash
# chk.sh DIR RESULT NAME : result of lay.cpp -> board, pictures, DRC, T-joints, sharp corners, forks (all at once)
S=/tmp/claude-1000/s/493168878518/scratchpad/pow; H=$(dirname $0); R=$H/../../..; B=$S/$3.kicad_pcb; export PATH=$PATH:/home/dima54/.local/node/bin
for x in dru pro; do cp $R/hardware/Power/MIRA_Power.kicad_$x $1/bare.kicad_$x; done
[ "$2" = - ] || python3 $H/emit.py $1 $2 $B 2>&1 | grep -v "swig\|Debug" | cut -c1-200
cp $R/hardware/Power/MIRA_Power.kicad_dru $S/$3.kicad_dru; cp $R/hardware/Power/MIRA_Power.kicad_pro $S/$3.kicad_pro
(bash $S/ren.sh $B $3 >/dev/null 2>&1 & kicad-cli pcb drc --format json --severity-all -o $S/$3.json $B >/dev/null & for t in tees sharp forks; do python3 $R/tools/upper/finish/$t.py $B 2>/dev/null | tail -4 | cut -c1-500 > $S/$3.$t & done; wait); for t in tees sharp forks; do echo "$t: $(cat $S/$3.$t)"; done
python3 - $S/$3.json <<'P'
import json,collections,sys
d=json.load(open(sys.argv[1])); print(collections.Counter((v['severity'],v['type']) for v in d['violations']), 'open',len(d['unconnected_items']))
for v in d['violations']+[dict(u,type='OPEN') for u in d['unconnected_items']]:
    if v['severity']=='error': print(v['type'],v['description'].split('(')[-1][:60],[(i['description'][:60],round(i['pos']['x'],2),round(i['pos']['y'],2)) for i in v['items']][:2])
P
