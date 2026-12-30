#!/bin/bash
# fin.sh NAME : teardrops, refill, DRC, facts
D=~/Projects/mira-afe/tools/upper/finish; cd $(dirname $0)/w; n=$1; for e in pro dru; do cp MIRA_AFE.kicad_$e $n.kicad_$e; cp MIRA_AFE.kicad_$e ${n}d.kicad_$e; done
eval python3 $D/drops_silk.py $n.kicad_pcb ${n}d.kicad_pcb $(cat $n.kicad_pcb.args) 2>&1 | grep -v "Debug\|leak" | tail -3
python3 -c "
import pcbnew,sys
b=pcbnew.LoadBoard('${n}d.kicad_pcb'); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save('${n}d.kicad_pcb')" 2>&1 | grep -v "Debug\|leak"
$D/check.sh ${n}d.kicad_pcb ${n}d.json | cut -c1-420
