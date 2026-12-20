#!/bin/bash
set -euo pipefail
handoff=$(realpath "$1")
fixed=$(realpath "$2")
out=$3
mkdir -p "$out"
prior="$handoff/chatgpt-fiscal-agent-native-integration-20261220"
for name in fiscal-social-financial-closure government-flow-accounting-closure government-income-production financial-intermediation-external-accounts external-financing-settlement primary-income-formation asset-linked-property-income claude-property-income-native-integration; do
    package="$handoff/chatgpt-$name-20261220"
    if [[ "$name" == claude-property-income-native-integration ]]; then package="$fixed"; fi
    bash "$package/Code/Stage.sh" "$prior" "$package" "$out/$name"
    prior="$out/$name"
done
local_delivery=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
mkdir "$out/enterprise"
cp "$prior"/*.py "$out/enterprise/"
cp "$local_delivery"/Code/{Enterprise,profit_bridge}.py "$out/enterprise/"
for name in AgentYear CashBridge; do
    patch --batch --forward -d "$out/enterprise" -p0 < "$local_delivery/Code/$name.patch"
done
