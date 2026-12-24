#!/bin/bash
# Fresh M22 runtime, fixed Claude package, new log directory.
set -euo pipefail
root=$(realpath "$1")
claude=$(realpath "$2")
logs=$(realpath -m "$3")
test -s "$root/workspace/runtime/cache/f27714111eef85defac5b4d70aa8950ed2642849/handoff/rp024-b12-11-investment-self-induction-20261219/Manifest.csv"
test ! -e "$root/runs"
mkdir "$logs"
(cd "$claude" && sha256sum -c SHA256SUMS.txt) > "$logs/Source.log"
bash "$claude/Apply_Overlay.sh" "$root" > "$logs/Overlay.log"
test "$(grep -c '^OK ' "$logs/Overlay.log")" = 10
test "$(grep -c '^DIFF ' "$logs/Overlay.log" || :)" = 0
unset SPE_M23_FOOD_VAT SPE_M23_F_START SPE_M23_LTG SPE_F_REBATE SPE_F_REBATE_BASIS
unset SPE_EXPECT_FORM SPE_BANK_ALLOC SPE_BANK_RISK SPE_BANK_RISK_PD SPE_CR_RISK SPE_CR_PRICE SPE_CR_HURDLE
unset SPE_ROW_CLR_LINEAGE_DIAG SPE_EXT_HURDLE_WAIVER_DIAG
printf 'case,policy,profile,exit_code,seconds\n' > "$logs/Execution.csv"
while read -r tag policy profile; do
    casefile="$logs/$tag.txt"
    printf '%s %s COMMON NONE 1 BOTH 0 0 2055 A\n' "$tag" "$policy" > "$casefile"
    rc=0
    start=$SECONDS
    bash "$claude/Run_Integrated.sh" "$root" "$profile" "$casefile" > "$logs/$tag.log" 2>&1 || rc=$?
    printf '%s,%s,%s,%s,%s\n' "$tag" "$policy" "$profile" "$rc" "$((SECONDS-start))" >> "$logs/Execution.csv"
done <<'CASES'
IQ0 SQ P0_ALL_OFF
IF0 F P0_ALL_OFF
IN0 N3 P0_ALL_OFF
IQ02 SQ P0_ALL_OFF
FLN F D1_CLR_LINEAGE
DF F D3_CLR_AND_WAIVER
CASES
