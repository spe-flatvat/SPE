#!/bin/bash
set -euo pipefail
root=$(realpath "$1")
prices=$(realpath "$2")
work=$(realpath "$3")
logs=$(realpath "$4")
run() {
 SPE_CAPITAL_SCOPE=ON1 SPE_DEBT_SOLVE="$1" bash "$work/Code/Run.sh" "$root" "$prices" "$2" "$3" "$4" ON ON R0 >"$logs/$4.log" 2>&1
}
jobs=()
for spec in 'SQ COMMON SQ' 'F COMMON F' 'N3 COMMON N3' 'N3 BOTH N3_BOTH'; do
 read -r policy tax name <<< "$spec"
 run "" "$policy" "$tax" "DEBT_$name" & jobs+=("$!")
done
for mode in LOW_SEED LOW_DAMPING; do
 run "$mode" N3 BOTH "DEBT_$mode" & jobs+=("$!")
done
status=0
for job in "${jobs[@]}"; do wait "$job" || status=1; done
if (( status == 0 )); then run LOW_SEED N3 BOTH DEBT_LOW_SEED_REPEAT; fi
exit "$status"
