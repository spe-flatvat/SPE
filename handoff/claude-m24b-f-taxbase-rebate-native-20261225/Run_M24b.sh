#!/bin/bash
# usage: Run_M24b.sh ROOT TAG GROWTH BASIS GATE [REFCSV]     F rebate candidate run (default OFF everywhere else)
#   GROWTH: 'default' (-0.5%) or a constant technology growth rate (0.0, 0.005, -0.005)
#   BASIS : BROAD_DIRECT | SQ_CONS | TAX4_REF (needs REFCSV = Tax_Sources.csv of the same-growth SQ run)     GATE: ON | OFF (OFF = diagnostic, unpaid appears as government unfunded)
# Requires the M22 cumulative stage + M24 overlays + Overlay/AgentYear.py, Overlay/NativeRebate.py of this folder.  Sequential only.
set -euo pipefail
root=$(realpath "$1"); tag=$2; g=$3; basis=$4; gate=$5; ref=${6:-}
cf=$(mktemp); echo "X_$tag F COMMON NONE 1 BOTH 0 0 2055 A" > "$cf"
export SPE_SS_INSTITUTION=S1 SPE_ROW_CAPACITY=ON SPE_HH_ASSET=ON SPE_COMMON_FINANCIAL_MARKET=ON SPE_AC_ROUTE=C_NEGATIVE_M05
export SPE_F_REBATE=ON SPE_F_REBATE_BASIS="$basis" SPE_F_REBATE_CASH_GATE="$gate"
[ "$g" = default ] || export SPE_AC_GROWTH="$g"
[ -z "$ref" ] || export SPE_F_REBATE_REF_CSV="$ref"
bash "$root/handoff/chatgpt-corporate-allocation-contract-credit-native-20261223/Code/Run.sh" "$root" < "$cf"; rm -f "$cf"
