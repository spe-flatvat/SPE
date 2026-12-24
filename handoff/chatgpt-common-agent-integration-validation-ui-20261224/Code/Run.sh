#!/bin/bash
# Args: fixed M22 package, newly prepared M22 root, fixed Claude native_overlay.
set -euo pipefail
package=$(realpath "$1")
root=$(realpath "$2")
overlay=$(realpath "$3")
unset SPE_EXPECT_FORM SPE_BANK_ALLOC SPE_BANK_RISK SPE_BANK_RISK_PD
unset SPE_CR_RISK SPE_CR_PRICE SPE_CR_HURDLE
if test -e "$root/runs"; then
    printf '%s\n' 'Use a freshly prepared M22 runtime root.' >&2
    exit 2
fi
test -s "$root/workspace/runtime/cache/f27714111eef85defac5b4d70aa8950ed2642849/handoff/rp024-b12-11-investment-self-induction-20261219/Manifest.csv" || {
    printf '%s\n' 'Fixed M22 Setup.sh has not completed.' >&2
    exit 2
}
mkdir "$root/independent-check"
log="$root/independent-check"
bash "$overlay/Apply_Overlay.sh" "$root/stages/bank_cb" > "$log/Overlay.log" 2>&1
printf 'case,exit_code,seconds\n' > "$log/Execution.csv"
run_case() {
    local tag=$1
    shift
    local start=$SECONDS rc=0
    printf '%s SQ COMMON NONE 1 BOTH 0 0 2055 A\n' "$tag" > "$log/Case.txt"
    env "$@" bash "$package/Run.sh" "$root" "$log/Case.txt" > "$log/$tag.log" 2>&1 || rc=$?
    printf '%s,%d,%d\n' "$tag" "$rc" "$((SECONDS-start))" >> "$log/Execution.csv"
}
run_case OFF
run_case E SPE_EXPECT_FORM=MEAN3
run_case A SPE_BANK_ALLOC=PRORATA
run_case B SPE_BANK_RISK=BOOKED
run_case CRR SPE_CR_RISK=ON
run_case CRP SPE_CR_RISK=ON SPE_CR_PRICE=ON
run_case CR SPE_CR_RISK=ON SPE_CR_PRICE=ON SPE_CR_HURDLE=ON
run_case INTEGRATED
