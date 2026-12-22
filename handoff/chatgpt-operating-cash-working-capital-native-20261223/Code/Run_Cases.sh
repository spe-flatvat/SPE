#!/bin/bash
set -euo pipefail
root=$(realpath "$1"); shift
h="$root/handoff"
prices="$h/chatgpt-common-investment-price-surplus-native-20261221/Sources"
income="$h/chatgpt-bank-income-credit-feedback-20261222"
run="$h/chatgpt-corporate-funding-plan-native-20261223/Code/Run.sh"
cases="$(dirname "$(realpath "$0")")/Cases.csv"
mkdir -p "$root/logs" "$root/runs"
pids=()
status=0
while IFS=, read -r policy tax tag seed row mode wish; do
 [[ "$policy" == policy ]] && continue
 [[ $# == 0 || " $* " == *" $tag "* ]] || continue
 ( SPE_WORKINGCAP="$mode" SPE_CORPORATE_FUNDING_PLAN=ON SPE_ROW_FUNDING="$row" \
   SPE_ROW_FUNDING_WISH="$wish" bash "$run" "$root" "$prices" "$income" "$policy" "$tax" "$tag" "$seed" 1 ) \
   > "$root/logs/$tag.log" 2>&1 &
 pids+=("$!")
 if (( ${#pids[@]} >= 6 )); then
   wait "${pids[0]}" || status=1
   pids=("${pids[@]:1}")
 fi
done < "$cases"
for pid in "${pids[@]}"; do wait "$pid" || status=1; done
exit "$status"
