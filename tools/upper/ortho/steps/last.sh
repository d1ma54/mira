#!/bin/bash
# last.sh NAME IN : clean -> teardrops everywhere -> fill -> DRC in the project copy -> neatness
O=~/Projects/mira-afe/tools/upper/ortho; F=~/Projects/mira-afe/tools/upper/finish; n=$1; Q(){ grep -v "Debug\|GetWidth\|leak"; }; D=chk/hardware/AFE
drc(){ kicad-cli pcb drc --format json --severity-all $3 -o $2 $1 >/dev/null 2>&1; }
for x in c $n; do for e in pro dru; do cp $D/MIRA_AFE.kicad_$e w/$x.kicad_$e; done; done; cp $2 $D/MIRA_AFE.kicad_pcb
for i in 1 2 3; do drc $D/MIRA_AFE.kicad_pcb chk/c$i.json; python3 $O/clean.py $D/MIRA_AFE.kicad_pcb w/c.kicad_pcb chk/c$i.json 2>&1 | Q | tee c.txt; cp w/c.kicad_pcb $D/MIRA_AFE.kicad_pcb; grep -q "removed 0" c.txt && break; done
NETS=$(python3 -c "
import pcbnew
b=pcbnew.LoadBoard('w/c.kicad_pcb'); print(','.join(sorted({t.GetNetname().split('/')[-1] for t in b.GetTracks() if t.GetNetname() and t.GetNetname()!='GND'})))" 2>/dev/null | tail -1)
python3 $F/drops_silk.py w/c.kicad_pcb w/${n}.kicad_pcb --in "20,20,155,44.72" "$NETS" --in "20,44.72,155,90" "$(echo $NETS | tr , '\n' | grep -v '^DAC_[AB][0-9]*$' | paste -sd,)" 2>&1 | Q | tail -2
python3 -c "
import pcbnew
b=pcbnew.LoadBoard('w/$n.kicad_pcb'); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save('w/$n.kicad_pcb')" 2>&1 | Q
for i in 1 2 3 4; do cp w/$n.kicad_pcb $D/MIRA_AFE.kicad_pcb; drc $D/MIRA_AFE.kicad_pcb chk/$n.json --schematic-parity
python3 - w/$n.kicad_pcb chk/$n.json <<'P' 2>&1 | Q | tee p.txt
import sys,json,pcbnew
b=pcbnew.LoadBoard(sys.argv[1]); d=json.load(open(sys.argv[2])); I={(round(i['pos']['x'],3),round(i['pos']['y'],3)) for v in d['violations'] if v['severity']=='error' for i in v['items'] if 'Teardrop' in i['description']}; K=[]
for z in list(b.Zones()):
    if z.IsTeardropArea() and any((round(z.GetPosition().x/1e6+dx,3),round(z.GetPosition().y/1e6+dy,3)) in I for dx in (0,.001,-.001) for dy in (0,.001,-.001)): b.Remove(z); K.append(z)
print('drops in the way',len(K)); K and (pcbnew.ZONE_FILLER(b).Fill(b.Zones()),b.Save(sys.argv[1]))
P
grep -q "way 0" p.txt && break; done
python3 -c "
import json,collections
d=json.load(open('chk/$n.json')); print(collections.Counter((v['severity'],v['type']) for v in d['violations']),'open',len(d['unconnected_items']),'parity',len(d['schematic_parity']))
[print(v['type'],v['description'][:120],[(i['description'][:70],i['pos']) for i in v['items']]) for v in [v for v in d['violations'] if v['type'] not in ('silk_overlap','lib_footprint_mismatch')][:12]]; 0 and [print(v['type'],v['description'][:120],[(i['description'][:70],i['pos']) for i in v['items']]) for v in d['violations'] if v['type'] not in ('silk_overlap','lib_footprint_mismatch')]"
for t in tees sharp forks dupes exits centre; do (python3 $F/$t.py w/$n.kicad_pcb 2>&1 | Q > c_$t.txt) & done; wait; for t in tees sharp forks dupes exits centre; do echo "$t: $(tail -1 c_$t.txt | cut -c1-150)"; done
