#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")" && pwd)
export OPENBLAS_NUM_THREADS=1 SPE_BANK_CB=M1 SPE_S1_CASH_DELIVERY=DIAGNOSTIC SPE_TRADE_DAYS=2
export SPE_TAX_FIXED_DIAGNOSTIC="$root/Code/Fixed_Tax_Diagnostic.csv"
export SPE_NATIVE_TAX_POLICY="$1" SPE_CORPORATE_DIAGNOSTIC="$2"
if [[ "$1" == F ]]; then
  export SPE_F_MED_DIAGNOSTIC=ON SPE_MED_INPUT_SHARE=.46
fi
exec bash "$root/handoff/chatgpt-bank-central-bank-liquidity-native-integration-20261220/Code/Cases.sh" "$root" C1E1D2 "$root/runs/$3"
