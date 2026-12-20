#!/bin/bash
set -euo pipefail
fixed=$(realpath "$1")
out=$2
this=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
# Build stages/choice using the fixed credit-allocation delivery first.
cp -R "$fixed" "$out"
for n in AgentYear CashBridge NativeAsset NativeCredit fin_credit NativeChoice; do
    patch --batch --forward -d "$out" -p0 < "$this/$n.patch"
done
cp "$this"/{NativeGov,gov_bond_market}.py "$out/"
