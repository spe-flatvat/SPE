#!/usr/bin/env bash
# Same steps as candidate run.sh + m24 run.sh setup, minus the exact-Python assertion (3.12.16 is not installable here).
set -euo pipefail
cand=$1; m24=$2; root=$3
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
cmp "$cand/config/Fixed_Dependencies.csv" "$m24/M22/Fixed_Dependencies.csv"
bash "$m24/M22/Setup.sh" "$root"
mv "$root/stages/bank_cb" "$root/stages/bank_cb_m22"
cp -a "$m24/Runtime/bank_cb" "$root/stages/bank_cb"
patch --batch --forward -d "$root/stages/bank_cb" -p1 < "$m24/Retained_Collateral.patch"
bash "$cand/code/Apply.sh" "$root/stages/bank_cb"
patch --batch --forward --fuzz=0 -d "$root/stages/bank_cb" -p1 < "$cand/code/F_Ledger_Guard.patch"
(cd "$root/stages/bank_cb" && sha256sum -c "$cand/config/Runtime_SHA256SUMS.txt" | grep -c ': OK$'; sha256sum --quiet -c "$cand/config/Runtime_SHA256SUMS.txt")
