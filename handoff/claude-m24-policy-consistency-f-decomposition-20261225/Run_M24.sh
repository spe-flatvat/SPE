#!/bin/bash
# usage: Run_M24.sh ROOT POLICY TAG GROWTH LAW FRATES [FSTART]
#   GROWTH: 'default' (C_NEGATIVE_M05 = -0.5%) or a constant technology growth rate (0.0, -0.005, ...)
#   LAW: OFF | LAW | LAW_YEAR     FRATES: '' (F as in the formal text) | SQ | NO_FOOD1 | NO_CUT33 | NO_BROAD (diagnostic control, default OFF)     FSTART: JAN (default) | APR
# Requires the M22 cumulative stage + M24 (A/C growth gate) overlay + this folder's Overlay/tax_policy.py (M23 LAW/LTG code + M24 diagnostic gate).  Sequential only.
set -euo pipefail
root=$(realpath "$1"); policy=$2; tag=$3; g=$4; law=$5; fr=${6:-}; fs=${7:-JAN}
cf=$(mktemp); echo "X_$tag $policy COMMON NONE 1 BOTH 0 0 2055 A" > "$cf"
export SPE_SS_INSTITUTION=S1 SPE_ROW_CAPACITY=ON SPE_HH_ASSET=ON SPE_COMMON_FINANCIAL_MARKET=ON SPE_AC_ROUTE=C_NEGATIVE_M05 SPE_M24_F_RATES="$fr" SPE_M23_F_START="$fs"
[ "$g" = default ] || export SPE_AC_GROWTH="$g"
[ "$law" = OFF ] || export SPE_M23_FOOD_VAT="$law"
bash "$root/handoff/chatgpt-corporate-allocation-contract-credit-native-20261223/Code/Run.sh" "$root" < "$cf"; rm -f "$cf"
