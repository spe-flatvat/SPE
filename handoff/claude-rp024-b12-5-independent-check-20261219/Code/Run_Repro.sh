#!/bin/bash
# B12-5 独立検算の再現手順（環境依存パスは環境変数で差し替え）。固定原本は変更しない。
# 前提: B12-5固定成果(72b5b97e…)を $T に、B11-4エンジン(固定)を $ENGINE に展開済み。
set -u
T=${T:?B12-5固定成果ディレクトリ}; ENGINE=${ENGINE:?}; F1=${F1:?}; CACHE=${CACHE:?}; TREES=${TREES:?}
W=${W:?作業ディレクトリ}; B5=${B5:?B11-5固定成果}; B124=${B124:?}; B123=${B123:?}; B122=${B122:?}; REPO=${REPO:?ローカルクローン}
C="--engine $ENGINE --f1 $F1 --cache $CACHE --trees $TREES"
mkdir -p $W && cd $W
for n in 1 2; do
  python3 -B $T/Run_Common.py $C --work off$n > off$n.log 2>&1
  python3 -B $T/Run_Common.py $C --work on$n --common-income > on$n.log 2>&1
done
python3 -B $T/Analyze_Common.py --engine $ENGINE --base $B5 --cache $CACHE --off off1 --on on1 --out out > analyze.log 2>&1
# 独立検算用ルートを作成
mkdir -p in && cd in
ln -sfn $T T; ln -sfn $B5 B5; ln -sfn $B124 B124; ln -sfn $B123 B123; ln -sfn $B122 B122; ln -sfn $REPO REPO; ln -sfn $ENGINE ENGINE; ln -sfn $W/out REGEN; ln -sfn $W/on1 RUNON1
R=native/B113_reallocation__C_NEGATIVE_M05
ln -sfn $W/off1/$R ROFF1; ln -sfn $W/off2/$R ROFF2; ln -sfn $W/on1/$R RON1; ln -sfn $W/on2/$R RON2
cd ..
python3 -I $(dirname $0)/Check.py $W/in $W/res > check.log 2>&1
