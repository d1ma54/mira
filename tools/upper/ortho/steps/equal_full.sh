#!/bin/bash
# full.sh NAME : chain, finishing, neatness against the released board
cd /tmp/claude-1000/s/493168878518/scratchpad/s2; eq/go.sh | grep -v "as it is\|RX\|TX"; ./last.sh $1 eq/e1.kicad_pcb 2>&1 | tail -9
F=~/Projects/mira-afe/tools/upper/finish; (python3 $F/exits.py w/$1.kicad_pcb -v 2>/dev/null | sort > nt/b.txt) & (python3 $F/tees.py w/$1.kicad_pcb nt/$1.json >/dev/null 2>&1) & wait; diff nt/a.txt nt/b.txt | cut -c1-200
python3 -c "
import json
A,B=[json.load(open(f'nt/{x}.json')) for x in ('now','$1')]; k=lambda z: json.dumps(z,sort_keys=True); s={k(z) for z in A}; [print('tee',k(z)) for z in B if k(z) not in s]"
