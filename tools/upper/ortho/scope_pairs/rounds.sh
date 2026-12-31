#!/bin/bash
# rounds.sh DUMP START OUT N SEED : N rounds of two 40 s runs, the better goes on
cp $2 $3; for k in $(seq $4); do (MT=1.5 BW=3000 ./go.sh $1 $3.a 40 3 $(($5+2*k)) $3 & MT=3 BW=3000 ./go.sh $1 $3.b 40 3 $(($5+2*k+1)) $3 & wait); python3 best.py $3 $3.a $3.b; [ "$(grep -c still $3.log)" = 0 ] && [ $k -ge $((${6:-99})) ] && break; done
