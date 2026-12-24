#!/bin/bash
# run.sh IN.kicad_pcb NETLIST.xml OUT.kicad_pcb [WORKDIR] : the whole board side of the six new slot pairs, from the released board of 24.12
# (commit b7ce9c5) and the netlist of the changed schematic. Needs numpy and numba (PYTHONPATH). Steps: draw.py (pairs, contacts, ground, small
# parts), apply.py (slow lines found by nego.py, right_half_60.json), rounding of the bends and T joins of the changed lines, slot_pairs.py
# (levels the halves), teardrops of the changed lines, names of the freed pads, prune.py (free ends of cut tracks). Check the result with ../finish/check.sh.
set -e; IN=$(readlink -f $1); NET=$(readlink -f $2); OUT=$(readlink -f $3); W=${4:-$(mktemp -d)}; H=$(dirname $(readlink -f $0)); U=$(dirname $H); q() { grep -v -e Debug -e leak || true; }
for i in 1 2 3 4 5; do cp ${IN%.kicad_pcb}.kicad_pro $W/$i.kicad_pro; cp ${IN%.kicad_pcb}.kicad_dru $W/$i.kicad_dru; done
NETS=$(cd $H; python3 -c "import json; from draw import CHANGED; print(','.join(sorted(CHANGED | {k.split('/')[-1] for k in json.load(open('right_half_60.json'))['nets']})))" 2>/dev/null)
python3 $H/draw.py $IN $W/1.kicad_pcb 2>&1 | q
python3 $H/apply.py $W/1.kicad_pcb $H/right_half_60.json $H/right_half.json $W/2.kicad_pcb 2>&1 | q
python3 $U/round_corners.py $W/2.kicad_pcb $H/sharp.json "--nets=$NETS" 2>&1 | q
echo '{}' > $W/t.json; python3 $U/tround.py $W/2.kicad_pcb $W/t.json "$NETS" 2>&1 | q
python3 $U/finish/slot_pairs.py $W/2.kicad_pcb $W/3.kicad_pcb 2>&1 | q | tail -1
python3 $U/finish/drops_silk.py $W/3.kicad_pcb $W/4.kicad_pcb --in "20,20,160,44.1;77,23,104,46.4;96,81,125,90.2" "$NETS" --in "77,23,104,44.1;96,81,125,90.2" 'GND,+3V3,+1V1,+2V5,Net-(C210-Pad1)' 2>&1 | q
python3 $H/diffnets.py $NET $W/4.kicad_pcb $W/5.kicad_pcb 2>&1 | q
kicad-cli pcb drc --format json --severity-all -o $W/5.json $W/5.kicad_pcb > /dev/null 2>&1; python3 $U/finish/prune.py $W/5.kicad_pcb $W/5.json 2>&1 | q     # free ends of old tracks
cp $W/5.kicad_pcb $OUT; echo done
