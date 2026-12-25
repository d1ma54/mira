#!/bin/bash
# run.sh NETLIST.xml OUTDIR : needs yosys and nextpnr-ecp5 in PATH (oss-cad-suite)
# PLAN=full run.sh ...       : the whole clock plan of the card instead of the pins alone; SEED=n : another start of the placer
D=$(dirname $(readlink -f $0)); python3 $D/pincheck.py $1 $2 || exit 1; cd $2
yosys -q -p 'read_verilog top.v; synth_ecp5 -top top -json top.json' 2>&1 | grep -v -e tri-state -e SystemVerilog
python3 -c "
import json,collections;m=json.load(open('top.json'))['modules']['top']['cells'];c=collections.Counter(x['type'] for x in m.values())
print({k:v for k,v in c.items() if any(s in k for s in('DDR','ECLK','CLKDIV','EHX','DELAY'))}); assert c['IDDRX2F']>=18 and c['ECLKSYNCB']>=1,'receiver was optimised away'" || exit 1
nextpnr-ecp5 --25k --package CABGA256 --speed 7 --json top.json --lpf top.lpf --textcfg top.cfg --timing-allow-fail --seed ${SEED:-1} > pnr.log 2>&1; r=$?
grep -E 'ERROR|Warning|Max frequency|ECLK|finished' pnr.log | sort | uniq; exit $r
