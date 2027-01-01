#!/usr/bin/env bash
set -euo pipefail
previous=$(realpath "$1")
cal=$(realpath "$2")
jobs=$(realpath "$3")
output=$(realpath -m "$4")
lanes=${5:-8}
mkdir "$output"
mkdir "$output/stages"
python "$previous/delivery/Check_Stage.py" "$previous/stage-audit" "$previous/fixed/code/stage.diff"
cp -a "$previous/stage-audit/stages/bank_cb" "$output/stages/"
cp "$cal/code/M25E.py" "$output/stages/bank_cb/M25E.py"
for path in workspace source Code Run.sh handoff cb inputs fiscal-source.git; do
    ln -s "$(realpath "$previous/runtime-adapter/$path")" "$output/$path"
done
export GIT_DIR="$output/fiscal-source.git"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
unset SPE_F_REPAY_FUNDABLE SPE_RESEARCH_FX_RECYCLE SPE_M25F_RENT SPE_M25B_MAXIT
bash "$previous/fixed/code/Run_Cases.sh" "$previous/engine/m24_v1/M22" "$output"     "$jobs" "$previous/engine/m24_v7_candidate/inputs" "$lanes"
