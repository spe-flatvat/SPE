#!/bin/sh
# usage: Run_Native.sh <W> <main-test(収納適用済みworktree)> <出力先(未作成)>   代表: C_NEGATIVE_M05 × COMPOUND、OFF→ON
set -u
W=$1; M=$2; O=$3; B=$M/engine/rp024
FIX=$(ls -d $W/cache/f27714111eef85defac5b4d70aa8950ed2642849/handoff/*b12-11*)
B1212=$W/cache/2812582f56f0e9e2cf564cf3c00732934c14c6db/handoff/rp024-b12-12-integrated-full-series-20261219
mkdir -p $O; export SPE_FIXED_BLOBS=$W/cache
for MODE in ${MODES:-OFF ON}; do
  S=$(date +%s)
  if [ $MODE = OFF ]; then EXTRA=""; else EXTRA="--b1212 $B1212"; fi
  python3 -B $(dirname $0)/Run_Selected.py $MODE $B -- $EXTRA --engine $B/b11-4-engine --cache $W/cache --trees $W/trees --fixed $FIX --work $O/$MODE --route C_NEGATIVE_M05 > $O/$MODE.log 2>&1
  echo "$MODE rc=$? elapsed=$(( $(date +%s)-S ))s" | tee -a $O/times.txt
done
