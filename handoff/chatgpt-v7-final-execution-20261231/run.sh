#!/usr/bin/env bash
set -euo pipefail
package=$(cd "$(dirname "$0")" && pwd)
m24=$(realpath "$1")
root=$(realpath -m "$2")
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
cmp "$package/config/Fixed_Dependencies.csv" "$m24/M22/Fixed_Dependencies.csv"
bash "$m24/run.sh" setup "$root"
bash "$package/code/Apply.sh" "$root/stages/bank_cb"
patch --batch --forward --fuzz=0 -d "$root/stages/bank_cb" -p1 < "$package/code/F_Ledger_Guard.patch"
(cd "$root/stages/bank_cb" && sha256sum -c "$package/config/Runtime_SHA256SUMS.txt")
jobs="$package/config/Representative.txt"
unset SPE_F_REPAY_FUNDABLE SPE_RESEARCH_FX_RECYCLE
if [[ -n ${SPE_CANDIDATE_GROWTH:-} ]]; then
    jobs=$(mktemp)
    trap 'rm -f "$jobs"' EXIT
    python3 - "$package/config/Representative.txt" "$jobs" "$SPE_CANDIDATE_GROWTH" <<'PY'
from decimal import Decimal
from pathlib import Path
import sys

source, target, raw = sys.argv[1:]
rate = Decimal(raw)
if not rate.is_finite() or not -1 < rate < 1:
    raise ValueError("SPE_CANDIDATE_GROWTH must be a finite decimal fraction between -1 and 1")
jobs = []
for line in Path(source).read_text().splitlines():
    if line.startswith("ZERO_"):
        jobs.append(line.replace("SPE_AC_GROWTH=0 ", f"SPE_AC_GROWTH={rate} ", 1))
Path(target).write_text("\n".join(jobs) + "\n")
PY
fi
bash "$m24/Run_Cases.sh" "$m24/M22" "$root" "$jobs" "$package/inputs" "${3:-2}" | tee "$root/Batch.log"
awk -v expected="$(wc -l < "$jobs")" 'NF {n++; if ($2 != "exit=0") bad++} END {exit(n != expected || bad != 0)}' "$root/Batch.log"
