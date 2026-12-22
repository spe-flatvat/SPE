#!/bin/bash
set -euo pipefail
root=$(realpath "$1")
prices=$(realpath "$2")
income=$(realpath "$3")
logs=$(realpath "$4")
cases=$(realpath "$5")
pids=()
status=0
while IFS=, read -r tag policy tax seed through trace; do
 [[ $tag == id ]] && continue
 SPE_TIMING_TRACE="$trace" SPE_CAPITAL_SCOPE=ON1 SPE_EQ_AUDIT=1 SPE_EQ_SEED="$seed" SPE_EQ_DAMPING=.35 SPE_EQ_NO_STEPPER=0 SPE_EQ_PROJECT=0 SPE_TRADE_THROUGH="$through" bash "$income/Code/Run.sh" "$root" "$prices" "$policy" "$tax" "$tag" ON ON R0 >"$logs/$tag.log" 2>&1 &
 pids+=("$!")
 if (( ${#pids[@]} >= 6 )); then
   wait "${pids[0]}" || status=1
   pids=("${pids[@]:1}")
 fi
done < "$cases"
for pid in "${pids[@]}"; do wait "$pid" || status=1; done
exit "$status"
