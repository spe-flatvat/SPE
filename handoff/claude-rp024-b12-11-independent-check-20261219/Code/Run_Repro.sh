#!/bin/bash
# B12-11 独立検算の再現手順。固定原本は変更しない。
set -u
T=${T:?B12-11固定成果}; B129=${B129:?}; B128=${B128:?}; B126=${B126:?}; B125=${B125:?}; B122=${B122:?}; B1210=${B1210:?Claude B12-10固定成果}; ENGINE=${ENGINE:?}; F1=${F1:?}; CACHE=${CACHE:?}; TREES=${TREES:?}; W=${W:?}; REPO=${REPO:?}
C="--engine $ENGINE --f1 $F1 --cache $CACHE --trees $TREES"
mkdir -p $W/out && cd $W
python3 -B $T/Static_Filter.py --base $B129 --out out > static.log 2>&1
python3 -B $T/Run_Filter.py --b129 $B129 --b128 $B128 --b126 $B126 --b125 $B125 --b122 $B122 $C --common-income --work on1 --decision-filter > on1.log 2>&1
python3 -B $T/Run_Filter.py --b129 $B129 --b128 $B128 --b126 $B126 --b125 $B125 --b122 $B122 $C --common-income --work off1 > off1.log 2>&1
python3 -B $T/Analyze_Filter.py --engine $ENGINE --cache $CACHE --base $B129 --audit $B1210 --on on1 --off off1 --out out > analyze.log 2>&1
mkdir -p in && cd in
for kv in T=$T B9=$B129 C10=$B1210 REPO=$REPO ON1=$W/on1 OFF1=$W/off1 REGEN=$W/out; do ln -sfn "${kv#*=}" "${kv%%=*}"; done
cd ..
python3 -I $(dirname $0)/Check11.py $W/in $W/res > check.log 2>&1
