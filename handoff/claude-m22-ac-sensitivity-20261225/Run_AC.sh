#!/bin/bash
# usage: Run_AC.sh ROOT ROUTE POLICY TAG     ROUTE in {C_NEGATIVE_M05, A_NEGATIVE_M05, C_BASE_1PCT}; POLICY in {SQ, F, N3}
# All additional candidates OFF (the integrated all-OFF profile).  Sequential only (shared fiscal-source.git).
set -euo pipefail
root=$(realpath "$1"); route=$2; policy=$3; tag=$4
case "$route" in C_NEGATIVE_M05|A_NEGATIVE_M05|C_BASE_1PCT) ;; *) echo "route not supported by the fixed M21/M22 schedules (limited STOP): $route"; exit 2;; esac
cf=$(mktemp); echo "X_$tag $policy COMMON NONE 1 BOTH 0 0 2055 A" > "$cf"
export SPE_AC_ROUTE="$route" SPE_SS_INSTITUTION=S1 SPE_ROW_CAPACITY=ON SPE_HH_ASSET=ON SPE_COMMON_FINANCIAL_MARKET=ON
bash "$root/handoff/chatgpt-corporate-allocation-contract-credit-native-20261223/Code/Run.sh" "$root" < "$cf"; rm -f "$cf"
