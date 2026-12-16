#!/bin/sh
# Usage: sh Run_All_Checks.sh REPO WORK OUT
#  REPO : git clone of spe-flatvat/SPE containing all pinned commits (e.g. git fetch origin '+refs/heads/*:refs/remotes/origin/*')
#  WORK : directory in which the fixed-runner re-execution output was written (see Reproduce.md); optional step
#  OUT  : output directory (will receive Results/)
set -e
REPO=$1; WORK=$2; OUT=$3
mkdir -p "$OUT/_fixed" "$OUT/Results" "$OUT/Logs"
ex() { # name commit path
  mkdir -p "$OUT/_fixed/$1"; git -C "$REPO" archive "$2" "$3" | tar -x -C "$OUT/_fixed/$1" --strip-components=2; }
ex T e841d10f4fe7cec66b3bd996be29101a9c3ab445 handoff/rp024-b10-5-integrated-full-series-20261216
ex B104 c8c7f178a2da278c763b9eda1f7591ce96b7113b handoff/rp024-b10-4-fiscal-crisis-resilience-20261216
ex B103 2d4a70abcfcff916b1980c7176d4e1358d06f061 handoff/rp024-b10-3-price-nominal-real-dynamics-20261216
ex B102 d3bf12ba23c51f0e5da55966b3f31060e776f018 handoff/rp024-b10-2-demand-supply-dynamics-20261216
ex B101 64b57d0b6da07fcd6214ba444a79113ff0b46e9d handoff/rp024-b10-1-growth-capital-model-20261216
ex B9 9ce5e961a153a96f6ee30fc6cec694d63d44e377 handoff/rp024-b9-integrated-full-series-20261216
F=$OUT/_fixed; C=$(dirname "$0"); R=$OUT/Results; L=$OUT/Logs
run() { name=$1; shift; python3 -I "$@" > "$L/$name.log" 2>&1 || echo "step $name exited non-zero (see log)"; }
run fixed_inputs $C/Check_Fixed_Inputs_B10.py "$REPO" $F/T $F/B101 $F/B102 $F/B103 $F/B104 $F/B9 $R
run part1 $C/Check_B10_part1.py $F/T $R
run part2 $C/Check_B10_part2.py $F/T $F/B9 $F/B104 $R
run part3 $C/Check_B10_part3.py $F/T $F/B9 $F/B103 $F/B104 $R
run part4 $C/Check_B10_part4.py $F/T $R
run part5 $C/Check_B10_part5.py $F/T $F/B101 $F/B102 $F/B103 $F/B104 $R
run part6 $C/Check_B10_part6.py $F/T $F/B9 $R
run browser $C/Browser_Check_B10.py $F/T $R      # needs Python Playwright and /usr/bin/google-chrome
if [ -d "$WORK/runs" ]; then
  run compare_rerun $C/Compare_Rerun.py $F/T "$WORK" $R
  run part7 $C/Check_B10_part7.py "$WORK" $R
fi
python3 -I $C/Merge_Checks.py $R
