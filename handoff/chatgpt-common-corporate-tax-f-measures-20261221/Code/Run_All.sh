#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
run() {
  { time bash Run.sh "$1" "$2" "$3"; } >"runs/$3.log" 2>&1
}
mkdir -p runs
pids=()
for policy in SQ F N3; do
  run "$policy" COMMON "${policy}_COMMON" & pids+=("$!")
done
for mode in RATE TAX INCOME HYPER BOTH; do
  run F "$mode" "F_$mode" & pids+=("$!")
done
run F BOTH F_REPEAT & pids+=("$!")
run F "" F_OFF & pids+=("$!")
status=0
for pid in "${pids[@]}"; do wait "$pid" || status=1; done
exit "$status"
