#!/bin/bash
set -euo pipefail
# From fiscal-work, with the fixed native stage already built.
export SPE_FISCAL_CASH=ON SPE_CLOSURE=ON SPE_GOV_UPSTREAM=ON SPE_GOV_ACCOUNTING=ON
export SPE_GOV_INCOME=FULL SPE_FINANCE=FULL SPE_EXTERNAL=FULL SPE_PRIMARY=FULL SPE_ASSET=FULL
export SPE_FCE_ROOT="$(realpath ../closure/inputs/handoff/claude-fiscal-agent-funds-circulation-20261220/)"
export SPE_PRIMARY_TABLE="$(realpath ../pi-work/delivery/Data/BOP_Primary_FY.csv)"
export SPE_ASSET_TABLE="$(realpath ../native-work/inputs/handoff/chatgpt-asset-linked-property-income-20261220/Data/External_Yields.csv)"
export SPE_CLAUDE_PROPERTY="$1"
bash run.sh ../native-work/stage "$2"
