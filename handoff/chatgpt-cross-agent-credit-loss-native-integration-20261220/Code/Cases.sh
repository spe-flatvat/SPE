#!/bin/bash
set -euo pipefail
root=$(realpath "$1")
caseid=$2
choice=${caseid:0:2}
route=${caseid:2:2}
export SPE_BANK_STRUCT=L3 SPE_HOUSEHOLD=H3 SPE_CROSS_LOSS=${caseid:4}
d=$(cd "$(dirname "$0")" && pwd)
export SPE_EXT_NATIVE=E2 SPE_REPAYMENT=R2 SPE_NATIVE_FIN=STANDARD SPE_NATIVE_ASSET=L3
export SPE_GOV_MARKET=G1 SPE_FIN_SECTOR=K3 SPE_INS_PENSION=P2 SPE_CB_INCOME=J2 SPE_PUBLIC_SS=S2
export SPE_FIN_BOJ="$root/inputs/handoff/claude-financial-agent-credit-supply-20261220/Data/BOJ_Heterogeneity_2026Q1.csv"
export SPE_CREDIT_CHOICE="$choice" SPE_NATIVE_ROW=E1 SPE_DISCONTINUITY=TRACE
case "$route" in
  E0) SPE_NATIVE_ROW= ;;
  E1) ;;
  A) SPE_DISCONTINUITY=NO_OLD_PRIORITY ;;
  B) SPE_DISCONTINUITY=OFFSET ;;
  *) exit 2 ;;
esac
exec bash "$d/Run.sh" "$root" DIV "$3"
