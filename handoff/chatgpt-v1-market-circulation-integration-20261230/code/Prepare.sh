#!/usr/bin/env bash
set -euo pipefail
pkg=$(realpath "$1")
work=$(realpath "$2")
safe=$(realpath "$3")
claude=$(realpath "$4")
runtime=$(realpath "$5")
inputs=$(realpath -m "$6")
code=$(cd "$(dirname "$0")" && pwd)
stage="$runtime/stages/bank_cb"
patch --batch -d "$stage" -p1 < "$work/Code/Research_v2.patch"
cp "$work/Code/Extend.py" "$stage/"
python -B "$work/Code/Integrate.py" "$stage"
for patcher in Recovery_Patch Solver_Depth Connect Connect_Household; do
    python -B "$safe/Code/$patcher.py" "$stage"
done
python -B "$claude/code/Closure_Patch.py" "$stage"
python -B "$code/Market_Patch.py" "$stage"
mkdir -p "$inputs"
cp "$pkg/Inputs/"* "$inputs/"
cp "$work/Inputs/Export_Path_M24j_SQ.csv" "$inputs/"
