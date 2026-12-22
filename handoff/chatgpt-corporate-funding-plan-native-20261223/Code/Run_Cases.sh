#!/bin/bash
set -euo pipefail
root=$(realpath "$1")
prices=$(realpath "$2")
income=$(realpath "$3")
code=$(dirname "$(realpath "$0")")
mkdir -p "$root/logs" "$root/runs"
pids=()
status=0
while IFS=, read -r policy tax tag seed row firm reference wish; do
  if [[ "$#" -gt 3 && " ${*:4} " != *" $tag "* ]]; then continue; fi
  SPE_CORPORATE_FUNDING_PLAN="$firm" SPE_ROW_FUNDING="$row" SPE_ROW_FUNDING_WISH="$wish" \
    bash "$code/Run.sh" "$root" "$prices" "$income" "$policy" "$tax" "$tag" "$seed" 1 \
    > "$root/logs/$tag.log" 2>&1 &
  pids+=("$!")
  if [[ "${#pids[@]}" == 6 ]]; then
    for pid in "${pids[@]}"; do wait "$pid" || status=1; done
    pids=()
  fi
done < <(tail -n +2 "$code/Cases.csv")
for pid in "${pids[@]}"; do wait "$pid" || status=1; done
exit "$status"
