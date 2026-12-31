#!/bin/bash
# rc.sh DUMP START OUT N SEED THREADS MT : one lineage, 45 s steps, log of each
cp $2 $3; for k in $(seq $4); do MT=$7 BW=${BWX:-400} ./gol.sh $1 $3.n 45 $6 $(($5+k)) $3; cp $3.n $3; cp $3.n.log $3.log; echo "$3 open $(grep -c still $3.log) $(grep apart $3.log | tail -n 1 | cut -c1-90)"; done
