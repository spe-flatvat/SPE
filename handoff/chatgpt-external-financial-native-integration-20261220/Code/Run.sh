#!/bin/bash
set -euo pipefail
root=$(realpath "$1")
mode=$2
out=$(realpath -m "$3")
h="$root/source/handoff"
export SPE_FCE_ROOT="$root/workspace/handoff/claude-fiscal-agent-funds-circulation-20261220"
export SPE_FISCAL_CASH=ON SPE_CLOSURE=ON SPE_GOV_UPSTREAM=ON SPE_GOV_ACCOUNTING=ON SPE_GOV_INCOME=FULL
export SPE_FINANCE=FULL SPE_EXTERNAL=FULL SPE_PRIMARY=FULL SPE_ASSET=FULL SPE_CLAUDE_PROPERTY=JOINT
export SPE_PRIMARY_TABLE="$h/chatgpt-primary-income-formation-20261220/Data/BOP_Primary_FY.csv"
export SPE_ASSET_TABLE="$h/chatgpt-asset-linked-property-income-20261220/Data/External_Yields.csv"
export SPE_PROFIT_SNA="$root/delivery/Data/SNA_FY2024_Corporate.csv"
export SPE_ENTERPRISE="$mode"
cd "$root/workspace"
bash "$h/chatgpt-fiscal-agent-native-integration-20261220/Code/Run.sh" "$root/stages/external_native" "$out"
