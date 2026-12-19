#!/bin/bash
# B12-8 独立検算の再現手順。固定原本は変更しない。環境変数で固定入力を指定する。
set -u
T=${T:?B12-8固定成果}; B126=${B126:?B12-6固定成果}; B125=${B125:?B12-5固定成果}; B122=${B122:?B12-2固定成果}; ENGINE=${ENGINE:?}; F1=${F1:?}; CACHE=${CACHE:?}; TREES=${TREES:?}; W=${W:?作業ディレクトリ}; REPO=${REPO:?ローカルクローン}
C="--engine $ENGINE --f1 $F1 --cache $CACHE --trees $TREES"
mkdir -p $W && cd $W
for n in 1 2; do
  python3 -B $T/Run_Investment.py --b126 $B126 --b125 $B125 --b122 $B122 $C --common-income --work on$n --new-expansion > on$n.log 2>&1
  python3 -B $T/Run_Investment.py --b126 $B126 --b125 $B125 --b122 $B122 $C --common-income --work off$n > off$n.log 2>&1
done
python3 -B $T/Analyze_Investment.py --engine $ENGINE --cache $CACHE --b126 $B126 --on on1 --off off1 --out out > analyze.log 2>&1
mkdir -p in && cd in
for kv in T=$T B126=$B126 REPO=$REPO ON1=$W/on1 ON2=$W/on2 OFF1=$W/off1 OFF2=$W/off2 REGEN=$W/out; do ln -sfn "${kv#*=}" "${kv%%=*}"; done
cd ..
python3 -I $(dirname $0)/Check.py $W/in $W/res > check.log 2>&1
