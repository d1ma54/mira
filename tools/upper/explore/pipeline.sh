#!/bin/bash
# pipeline.sh <variant dir> : the variant dir holds v.kicad_pcb (AFE 0.18.3 state + the placement of the variant), v.kicad_pro,
# v.kicad_dru. Lays everything that depends on the placement of the upper zone and writes score.json:
# capacitors at the FPGA -> reference buses -> register control bus -> scope driver outputs -> DRC -> open lane ends.
D=$1; T=/home/dima54/Projects/mira/tools/upper; P=$D/v.kicad_pcb; cp $D/v.kicad_pro $D/pro.keep
run() { n=$1; shift; timeout ${TMO:-1500} /usr/bin/python3 "$@" > $D/$n.log 2>&1; cp $D/pro.keep $D/v.kicad_pro; }
run caps  $T/caps_fpga_south.py $P 1.0
run ref   $T/ref_bus.py $P
run srrow $T/sr_bus.py $P --tight --rows-only
run srfpg $T/sr_bus.py $P --tight --no-rows
TMO=3000 run scope $T/scope_out.py $P
timeout 200 kicad-cli pcb drc --format json --severity-all -o $D/drc.json $P > /dev/null 2>&1
run lanes $T/scout/lanes_north.py $P
/usr/bin/python3 $T/explore/score.py $D > $D/score.txt 2>&1
