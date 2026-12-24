#!/bin/bash
# usage: Run_Integrated.sh ROOT PROFILE [CASEFILE]   (CASEFILE line: X_<TAG> <POLICY> COMMON NONE 1 BOTH 0 0 2055 A ; default Config/Representative_SQ.txt)
# Sequential only (shared fiscal-source.git).  Requires the M22 runtime package (9a968817) already set up at ROOT and Apply_Overlay.sh applied.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); root=$(realpath "$1"); profile=$2; casefile=$(realpath "${3:-$here/Config/Representative_SQ.txt}")
line=$(awk -F, -v p="$profile" '$1==p{print $3}' "$here/Config/Profiles.csv"); [ -n "$(awk -F, -v p="$profile" '$1==p' "$here/Config/Profiles.csv")" ] || { echo "unknown profile"; exit 2; }
for kv in $line; do export "$kv"; done
export SPE_SS_INSTITUTION=S1 SPE_ROW_CAPACITY=ON SPE_HH_ASSET=ON SPE_COMMON_FINANCIAL_MARKET=ON
exec bash "$root/handoff/chatgpt-corporate-allocation-contract-credit-native-20261223/Code/Run.sh" "$root" < "$casefile"
