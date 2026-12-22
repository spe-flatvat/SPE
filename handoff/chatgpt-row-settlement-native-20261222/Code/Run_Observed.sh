#!/bin/bash
set -euo pipefail
root=$(realpath "$1")
prices=$(realpath "$2")
income=$(realpath "$3")
logs=$(realpath "$4")
mkdir -p "$root/runs" "$logs"
pids=()
while read -r policy tax tag trace; do
  (
    TIMEFORMAT='elapsed_sec=%R'
    time SPE_ROW_CASH_TRACE="$trace" SPE_TIMING_TRACE=1 SPE_CAPITAL_SCOPE=ON1 \
      SPE_EQ_AUDIT=1 SPE_EQ_SEED=1 SPE_EQ_DAMPING=.35 SPE_EQ_NO_STEPPER=0 SPE_EQ_PROJECT=0 \
      SPE_TRADE_THROUGH=2055 bash "$income/Code/Run.sh" "$root" "$prices" \
      "$policy" "$tax" "$tag" ON ON R0
  ) > "$logs/$tag.log" 2>&1 &
  pids+=("$!")
done <<'CASES'
SQ COMMON ROW_SQ 1
F COMMON ROW_F 1
N3 COMMON ROW_N3 1
N3 BOTH ROW_BOTH 1
N3 BOTH ROW_BOTH_REPEAT 1
N3 BOTH ROW_BOTH_OFF 0
CASES
status=0
for pid in "${pids[@]}"; do wait "$pid" || status=1; done
exit "$status"
