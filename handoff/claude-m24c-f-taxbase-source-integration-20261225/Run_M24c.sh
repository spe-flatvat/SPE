#!/bin/bash
# usage: Run_M24c.sh ROOT TAG POLICY(SQ|F) GROWTH(default|0.0|-0.005|0.005) [BASE_CSV]
#   BASE_CSV: Data/F_Base_Input_*.csv (validated by FBaseInput; an UPPER_BOUND_DIAGNOSTIC table also needs SPE_F_BASE_ALLOW_BOUND=ON, set here only when BASE_CSV is given)
# Needs the M22 cumulative stage + M24/M24b overlays + Overlay/AgentYear.py and Overlay/FBaseInput.py of this folder.  Sequential only.
set -euo pipefail
root=$(realpath "$1"); tag=$2; pol=$3; g=$4; csvf=${5:-}
cf=$(mktemp); echo "X_$tag $pol COMMON NONE 1 BOTH 0 0 2055 A" > "$cf"
export SPE_SS_INSTITUTION=S1 SPE_ROW_CAPACITY=ON SPE_HH_ASSET=ON SPE_COMMON_FINANCIAL_MARKET=ON SPE_AC_ROUTE=C_NEGATIVE_M05
[ "$g" = default ] || export SPE_AC_GROWTH="$g"
[ -z "$csvf" ] || export SPE_F_BASE_CSV="$(realpath "$csvf")" SPE_F_BASE_ALLOW_BOUND=ON
bash "$root/handoff/chatgpt-corporate-allocation-contract-credit-native-20261223/Code/Run.sh" "$root" < "$cf"; rm -f "$cf"
