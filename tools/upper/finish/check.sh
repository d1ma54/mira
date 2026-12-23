#!/bin/bash
# check.sh BOARD OUT.json : full DRC with schematic parity; prints errors, unconnected items and warnings by type.
kicad-cli pcb drc --format json --severity-all --schematic-parity -o "$2" "$1" >/dev/null 2>&1
python3 - "$2" <<'P'
import json,sys,collections as C
d=json.load(open(sys.argv[1])); V=d['violations']
print('errors',sum(v['severity']=='error' for v in V),'unconnected',len(d['unconnected_items']),'parity',len(d['schematic_parity']),dict(C.Counter(v['type'] for v in V)))
for v in V:
    if v['severity']=='error': print('  ',v['type'],v['description'][-70:],[(i['description'][:60],i['pos']['x'],i['pos']['y']) for i in v['items']])
for v in d['unconnected_items']: print('   open',[(i['description'][:70],i['pos']['x'],i['pos']['y']) for i in v['items']])
P
