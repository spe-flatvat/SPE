#!/bin/bash
# usage: Run_M25.sh ROOT POLICY TAG GROWTH LAW      GROWTH = 'default' (C_NEGATIVE_M05, -0.5%) or a constant technology growth rate (e.g. 0.0025); LAW = OFF|ON
# Requires: M24 overlay applied (Apply_Overlay_M24.sh) and the M23 tax_policy.py overlay (Overlay/tax_policy.py, sha256 in Config/Overlay_Ledger_M25.csv).  Sequential only.
set -euo pipefail
root=$(realpath "$1"); policy=$2; tag=$3; g=$4; law=$5
cf=$(mktemp); echo "X_$tag $policy COMMON NONE 1 BOTH 0 0 2055 A" > "$cf"
export SPE_SS_INSTITUTION=S1 SPE_ROW_CAPACITY=ON SPE_HH_ASSET=ON SPE_COMMON_FINANCIAL_MARKET=ON SPE_AC_ROUTE=C_NEGATIVE_M05
[ "$g" = default ] || export SPE_AC_GROWTH="$g"
[ "$law" = ON ] && export SPE_M23_FOOD_VAT=LAW
bash "$root/handoff/chatgpt-corporate-allocation-contract-credit-native-20261223/Code/Run.sh" "$root" < "$cf"; rm -f "$cf"
