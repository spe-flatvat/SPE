#!/bin/sh
# Usage: sh Run_All_Checks_B11.sh REPO WORK WORK2 OUT
#  REPO  : full clone of spe-flatvat/SPE containing all pinned commits
#  WORK  : my re-execution of the delivered Run.py (WORK/native/<job>/...); WORK2 : my re-execution of the 15 reused series (Rerun_Reused15.py)
#  OUT   : output directory (receives Results/ Logs/ _fixed/)
#  PATH must contain a `curl` shim if raw.githubusercontent.com is not reachable (see Reproduce.md)
set -e
REPO=$1; WORK=$2; WORK2=$3; OUT=$4; C=$(cd "$(dirname "$0")" && pwd)
F=$OUT/_fixed; R=$OUT/Results; L=$OUT/Logs; mkdir -p "$F" "$R" "$L"
ex() { mkdir -p "$F/$1"; git -C "$REPO" archive "$2" "$3" | tar -x -C "$F/$1" --strip-components=2; }
ex T 3357cf16337a575635fbfd8dbcb4204b20fb874e handoff/rp024-b11-4-integrated-full-series-20261218
ex B105 e841d10f4fe7cec66b3bd996be29101a9c3ab445 handoff/rp024-b10-5-integrated-full-series-20261216
ex B111 36969610f527a84b3f754653bf37cdfd99d9ac14 handoff/rp024-b11-1-capital-evidence-20261217
mkdir -p "$F/B111raw" "$F/B10UI"
for f in s22n ss1 fcm1n a3; do git -C "$REPO" show 36969610f527a84b3f754653bf37cdfd99d9ac14:handoff/rp024-b11-1-capital-evidence-20261217/raw/$f.xlsx > "$F/B111raw/$f.xlsx"; done
for f in Sources.csv SNA_Bridge.csv; do cp "$F/B111/$f" "$F/B111raw/$f"; done
for f in Comparison.html Annual_A_NEGATIVE_M05_ON.csv Annual_C_NEGATIVE_M05_ON.csv Annual_C_BASE_1PCT_ON.csv; do git -C "$REPO" show e841d10f4fe7cec66b3bd996be29101a9c3ab445:handoff/rp024-b10-5-integrated-full-series-20261216/$f > "$F/B10UI/$f"; done
run() { name=$1; shift; python3 -I "$@" > "$L/$name.log" 2>&1 || echo "step $name exited non-zero (see log)"; }
run fixed_inputs $C/Check_Fixed_Inputs_B11.py "$REPO" $F/T $R
run part1 $C/Check_B11_part1.py $F/T $R
run part2 $C/Check_B11_part2.py $F/T $R
run part3 $C/Check_B11_part3.py $F/T $R
run part4 $C/Check_B11_part4.py $F/T $R
run part5 $C/Check_B11_part5.py $F/T $F/B111raw $R
run part6 $C/Check_B11_part6.py $F/T $F/B105 "$WORK" $R
run part7 $C/Check_B11_part7.py $R "$WORK" "$WORK2"
run part8 $C/Check_B11_part8.py $F/T $R
run compare_rerun $C/Compare_Rerun_B11.py $F/T $R "$WORK" "$WORK2"
python3 -B $C/Regenerate_And_Compare_B11.py $F/T "${CACHE:-$WORK/../cache}" "$WORK" $F/B10UI $R > "$L/regen.log" 2>&1 || echo "regen step exited non-zero (see log)"
run browser $C/Browser_Check_B11.py $F/T $R      # needs Python Playwright and /usr/bin/google-chrome
python3 -I $C/Merge_Checks_B11.py $R
