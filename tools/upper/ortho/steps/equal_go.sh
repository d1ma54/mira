#!/bin/bash
# go.sh : memory -> pairs again -> equal -> rules
cd /tmp/claude-1000/s/493168878518/scratchpad/s2; O=~/Projects/mira-afe/tools/upper/ortho; Q(){ grep -v "Debug\|leak\|GetWidth"; }
python3 $O/memory.py eq/now.kicad_pcb eq/m1.kicad_pcb 2>&1 | grep "Error"
python3 $O/adc_pairs.py eq/m1.kicad_pcb eq/a1.kicad_pcb --again 2>&1 | Q | cut -c1-200
python3 $O/equal.py eq/a1.kicad_pcb eq/e1.kicad_pcb 2>&1 | Q
(eq/drc.sh eq/e1.kicad_pcb | grep -v "track_dangling.*GND") & (python3 skew.py eq/e1.kicad_pcb 2>&1 | grep "^LINK\|^SA_CLK\|^SB_CLK\|^S[AB]_D[07]\|^##" | cut -c1-60) & wait
