#!/bin/bash
# fin.sh BASE DUMP RESULT NAME : copper on the board, clean, teardrops, fill, DRC
O=~/Projects/mira-afe/tools/upper/ortho; F=~/Projects/mira-afe/tools/upper/finish; n=$4; Q(){ grep -v "Debug\|GetWidth\|leak"; }
for x in $n.1 $n.2 $n.3 $n; do cp MIRA_AFE.kicad_pro $x.kicad_pro; cp MIRA_AFE.kicad_dru $x.kicad_dru; done
python3 ./apply2.py $1 $2 $3 $n.1.kicad_pcb 2>&1 | Q
python3 - $n.1.kicad_pcb $1.pair <<'P' 2>&1 | Q
import pcbnew,sys,json
b=pcbnew.LoadBoard(sys.argv[1]); s={n for m in json.load(open(sys.argv[2]))['mates'] for n in m}
[t.SetLocked(False) for t in b.GetTracks() if t.GetNetname() in s]; b.Save(sys.argv[1])
P
python3 $O/round.py $n.1.kicad_pcb $n.2.kicad_pcb 2>&1 | Q | head -3
kicad-cli pcb drc --format json --severity-all -o $n.c.json $n.2.kicad_pcb >/dev/null 2>&1; python3 $O/clean.py $n.2.kicad_pcb $n.3.kicad_pcb $n.c.json 2>&1 | Q
cat $n.1.kicad_pcb.args $n.2.kicad_pcb.args 2>/dev/null | tr '\n' ' ' > $n.args; eval python3 $F/drops_silk.py $n.3.kicad_pcb $n.kicad_pcb $(cat $n.args) 2>&1 | Q | tail -2
python3 -c "
import pcbnew
b=pcbnew.LoadBoard('$n.kicad_pcb'); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save('$n.kicad_pcb')" 2>&1 | Q
$F/check.sh $n.kicad_pcb $n.json | cut -c1-330
python3 pairs.py $n.kicad_pcb 2>/dev/null
