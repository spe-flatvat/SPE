#!/bin/bash
# usage: Run_M24.sh ROOT KIND POLICY TAG [VALUE]
#   KIND = default | route:<C_NEGATIVE_M05|A_NEGATIVE_M05|C_BASE_1PCT> | growth | series:A | series:C
#   growth: VALUE = constant technology growth rate (e.g. 0.0 or -0.0025) on the C_NEGATIVE_M05 opening state; series: old-event-series candidate (-0.5% path)
# POLICY in {SQ,F,N3}.  All additional candidates OFF.  Sequential only (shared fiscal-source.git).  Add SPE_AC_TRACE=<file> / SPE_AC_OPTIONS_DUMP=<file> for the diagnostics.
set -euo pipefail
root=$(realpath "$1"); kind=$2; policy=$3; tag=$4; value=${5:-}
here=$(cd "$(dirname "$0")" && pwd)
cf=$(mktemp); echo "X_$tag $policy COMMON NONE 1 BOTH 0 0 2055 A" > "$cf"
export SPE_SS_INSTITUTION=S1 SPE_ROW_CAPACITY=ON SPE_HH_ASSET=ON SPE_COMMON_FINANCIAL_MARKET=ON
case "$kind" in
  default) ;;
  route:*) export SPE_AC_ROUTE="${kind#route:}";;
  growth) export SPE_AC_ROUTE=C_NEGATIVE_M05 SPE_AC_GROWTH="$value";;
  series:A|series:C) export SPE_AC_ROUTE=C_NEGATIVE_M05 SPE_AC_TECH_SERIES="$here/Config/Tech_Series_${kind#series:}_old_NEGATIVE_M05.json";;
  *) echo "unknown kind (limited STOP: no other route or value is derived)"; exit 2;;
esac
bash "$root/handoff/chatgpt-corporate-allocation-contract-credit-native-20261223/Code/Run.sh" "$root" < "$cf"; rm -f "$cf"
