#!/bin/bash
set -euo pipefail
root=$(realpath "$1")
prices=$(realpath "$2")
income=$(realpath "$3")
policy=$4
tax=$5
tag=$6
seed=$7
observe=$8
TIMEFORMAT='elapsed_sec=%R'
time SPE_EXTERNAL_FINANCE_OBSERVE="$observe" SPE_ROW_CASH_TRACE=1 SPE_TIMING_TRACE=1 SPE_CAPITAL_SCOPE=ON1 \
  SPE_EQ_AUDIT=1 SPE_EQ_SEED="$seed" SPE_EQ_DAMPING=.35 SPE_EQ_NO_STEPPER=0 SPE_EQ_PROJECT=0 \
  SPE_TRADE_THROUGH=2055 bash "$income/Code/Run.sh" "$root" "$prices" "$policy" "$tax" "$tag" ON ON R0
