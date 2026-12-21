#!/bin/bash
set -euo pipefail
root=$(realpath "$1")
export SPE_GOV_CAPITAL= SPE_UNDERWRITING_AUDIT="$7"
exec bash "$root/handoff/chatgpt-anchor-transfer-native-integration-20261221/Code/Run.sh" "$root" "$2" "$3" "$4" "$5" "$6"
