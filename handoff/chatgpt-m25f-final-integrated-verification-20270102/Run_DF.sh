#!/usr/bin/env bash
set -euo pipefail
# Run from the root containing prior Work stages and m25final.
root=$(realpath m25final/run)
mkdir "$root/stages/bank_cb"
cp -a m25cal/run/stages/bank_cb/. "$root/stages/bank_cb/"
for patch in f g h; do
    python -I -B "m25final/fixed/code/apply_m25${patch}.py" "$root/stages/bank_cb"
done
for path in workspace source Code Run.sh handoff cb inputs fiscal-source.git; do
    ln -s "$(realpath "m25f/runtime-adapter/$path")" "$root/$path"
done
export GIT_DIR="$root/fiscal-source.git"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
bash m25f/fixed/code/Run_Cases.sh m25f/engine/m24_v1/M22 "$root" m25final/delivery/Executed.txt m25f/engine/m24_v7_candidate/inputs "${1:-8}"
