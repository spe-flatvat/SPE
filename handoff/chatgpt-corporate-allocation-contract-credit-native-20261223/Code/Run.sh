#!/bin/bash
set -euo pipefail
root=$(realpath "$1")
h="$root/handoff"
mkdir -p "$root/logs"
pids=()
while read -r tag policy tax row seed mode solver trace through priority; do
 (SPE_CONTRACT_PRIORITY="$priority" SPE_CONVDIAG="$trace" SPE_CONV_ZERO_FACE="$solver" SPE_WORKINGCAP="$mode" \
    SPE_CORPORATE_FUNDING_PLAN=ON SPE_ROW_FUNDING="$([[ $row == NONE ]] || printf '%s' "$row")" \
    SPE_ROW_FUNDING_WISH=15 SPE_EXTERNAL_FINANCE_OBSERVE=1 SPE_ROW_CASH_TRACE=1 SPE_TIMING_TRACE=1 \
    SPE_CAPITAL_SCOPE=ON1 SPE_EQ_AUDIT=1 SPE_EQ_SEED="$seed" SPE_EQ_DAMPING=.35 \
    SPE_EQ_NO_STEPPER=0 SPE_EQ_PROJECT=0 SPE_TRADE_THROUGH="$through" \
    bash "$h/chatgpt-bank-income-credit-feedback-20261222/Code/Run.sh" "$root" \
    "$h/chatgpt-common-investment-price-surplus-native-20261221/Sources" "$policy" "$tax" "$tag" ON ON R0 \
    ) > "$root/logs/$tag.log" 2>&1 &
 pids+=("$!")
done
status=0
for pid in "${pids[@]}"; do wait "$pid" || status=1; done
exit "$status"
