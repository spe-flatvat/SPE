#!/bin/bash
set -euo pipefail
prior=$(realpath "$1")
delivery=$(realpath "$2")
out=$3
mkdir "$out"
for name in AgentYear CashBridge Closure ExternalSettlement Finance Government IncomeProduction MedicalLink NativeDispatch PrimaryIncome RunSelected Settlement StageHook; do
    cp "$prior/$name.py" "$out/"
done
for name in AgentYear CashBridge; do
    patch --batch --forward -d "$out" -p0 < "$delivery/Code/$name.patch"
done
cp "$delivery/Code/AssetIncome.py" "$out/"
