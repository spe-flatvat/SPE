#!/usr/bin/env bash
set -euo pipefail
root=$(realpath "$1")
v7=$(realpath "$2")
m24=$(realpath "$3")
fixed=$(realpath "$4")
out=$(realpath "$5")
lanes=${6:-4}
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export GIT_DIR="$root/fiscal-source.git"
unset SPE_F_REPAY_FUNDABLE SPE_RESEARCH_FX_RECYCLE
cmp "$v7/config/Fixed_Dependencies.csv" "$m24/M22/Fixed_Dependencies.csv"
if [[ ${SPE_V7_STAGE_ALREADY_APPLIED:-0} != 1 ]]; then
    bash "$v7/code/Apply.sh" "$root/stages/bank_cb"
patch --batch --forward --fuzz=0 -d "$root/stages/bank_cb" -p1 < "$v7/code/F_Ledger_Guard.patch"
fi
(cd "$root/stages/bank_cb" && sha256sum -c "$v7/config/Runtime_SHA256SUMS.txt") > "$out/Runtime_Check.log"
diff -qr --exclude='__pycache__' "$v7/Runtime/bank_cb" "$root/stages/bank_cb"
cp -a "$root/stages/bank_cb" "$root/stages/official-v7"
mkdir -p "$out/settings"
cp "$fixed/settings/jobs_A.txt" "$fixed/settings/jobs_H.txt" "$out/settings/"
awk '$1 ~ /^(O|OC)_/' "$fixed/settings/jobs_A.txt" > "$out/settings/Formal.txt"
awk '$1 ~ /^(V6|V6C)_/' "$fixed/settings/jobs_A.txt" > "$out/settings/Candidate.txt"
awk '$1 ~ /^O_/' "$fixed/settings/jobs_A.txt" | sed 's/^O_/OFF_/' > "$out/settings/Patched_Off.txt"
diff -u <(sed -E "s/^O_//;s/[[:blank:]]+$//" "$out/settings/Formal.txt" | sed -n '1,6p') <(sed -E "s/[[:blank:]]+$//" "$v7/config/Representative.txt")
runner="$fixed/code/Run_Cases.sh"
run() {
    bash "$runner" "$m24/M22" "$root" "$1" "$v7/inputs" "$lanes" | tee "$2"
}
run "$out/settings/Formal.txt" "$out/Formal_Run.log"
for step in apply_m25b apply_m25a_e apply_m25c apply_m25d apply_m25e; do
    python3 -I -B "$fixed/code/$step.py" "$root/stages/bank_cb"
done > "$out/Research_Apply.log"
run "$out/settings/jobs_H.txt" "$out/Stop_Run.log"
cat "$out/settings/Candidate.txt" "$out/settings/Patched_Off.txt" > "$out/settings/Research.txt"
run "$out/settings/Research.txt" "$out/Research_Run.log"
