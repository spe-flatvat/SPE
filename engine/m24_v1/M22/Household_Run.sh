#!/bin/bash
set -euo pipefail
root=$(realpath "$1")
mode=$2
case_file=$(realpath "$3")
export SPE_SS_INSTITUTION=S1 SPE_ROW_CAPACITY=ON SPE_HH_ASSET="$mode"
exec bash "$root/handoff/chatgpt-corporate-allocation-contract-credit-native-20261223/Code/Run.sh" "$root" < "$case_file"
