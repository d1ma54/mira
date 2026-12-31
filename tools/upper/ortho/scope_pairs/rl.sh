#!/bin/bash
# rb.sh DUMP START OUT N SEED
cp $2 $3; for k in $(seq $4); do (MT=3 BW=3000 ./gol.sh $1 $3.a 45 3 $(($5+2*k)) $3 & MT=4 BW=3000 ./gol.sh $1 $3.b 45 3 $(($5+2*k+1)) $3 & wait); python3 best.py $3 $3.a $3.b; done
