#!/bin/bash
# chain.sh NAME : S2 -> channels -> ids -> hand-made result h10 -> square -> round -> DRC and neatness
O=~/Projects/mira-afe/tools/upper/ortho; F=~/Projects/mira-afe/tools/upper/finish; n=$1; Q(){ grep -v "Debug\|GetWidth\|leak"; }
{ python3 $O/adc_pairs.py w/S1.kicad_pcb w/S2.kicad_pcb && python3 $O/chan.py w/S2.kicad_pcb w/S3.kicad_pcb && python3 $O/ids.py w/S3.kicad_pcb w/S4.kicad_pcb; } 2>&1 | grep "Error"
cp w/S3.kicad_pcb.args w/S4.kicad_pcb.args; ./prep.sh w/S4.kicad_pcb o11.txt; python3 carry.py o10.txt r10.txt o11.txt s11.txt | head -8; python3 hand.py o11.txt s11.txt h11.txt
python3 ign.py o1.txt o11.txt ign11.txt >/dev/null; START=h11.txt NEWU=o11.txt.new IGN=ign11.txt SQUARE=1 ./ortho o11.txt q11.txt 1 1 1 2>&1 | tail -2
python3 $O/apply.py w/S4.kicad_pcb o11.txt q11.txt w/${n}a.kicad_pcb --all 2>&1 | grep "units\|Error"
python3 $O/square.py w/${n}a.kicad_pcb w/${n}b.kicad_pcb -v 2>&1 | Q > sq.txt; grep "done\|^left\|Error" sq.txt
python3 $O/round.py w/${n}b.kicad_pcb w/$n.kicad_pcb 2>&1 | Q > rd.txt; head -2 rd.txt; grep Error rd.txt
./finq.sh $n > $n.txt 2>&1; python3 sdrc.py w/${n}d.json 0 60 | cut -c1-330
for t in tees sharp forks dupes exits centre; do (python3 $F/$t.py w/${n}d.kicad_pcb 2>&1 | Q > c_$t.txt) & done; wait; for t in tees sharp forks dupes exits centre; do echo "$t: $(tail -1 c_$t.txt | cut -c1-200)"; done
