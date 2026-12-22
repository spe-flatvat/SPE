#!/bin/bash
set -euo pipefail
root=$(realpath "$1")
prices=$(realpath "$2")
work=$(realpath "$3")
logs=$(realpath "$4")
cases=$(realpath "$5")
jobs=()
status=0
while IFS=, read -r id policy tax seed damping no_stepper projection through; do
 if [[ "$id" == id ]]; then continue; fi
 SPE_CAPITAL_SCOPE=ON1 SPE_EQ_AUDIT=1 SPE_EQ_SEED="$seed" SPE_EQ_DAMPING="$damping" SPE_EQ_NO_STEPPER="$no_stepper"  SPE_EQ_PROJECT="$projection" SPE_TRADE_THROUGH="$through"  bash "$work/Code/Run.sh" "$root" "$prices" "$policy" "$tax" "$id" ON ON R0 >"$logs/$id.log" 2>&1 &
 jobs+=("$!")
 if (( ${#jobs[@]} >= 6 )); then
   wait "${jobs[0]}" || status=1
   jobs=("${jobs[@]:1}")
 fi
done < "$cases"
for job in "${jobs[@]}"; do wait "$job" || status=1; done
exit "$status"
