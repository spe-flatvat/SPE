#!/bin/bash
set -euo pipefail
src=$(realpath "$1")
delivery=$(realpath "$2")
out=$3
mkdir "$out"
for name in AgentYear CashBridge Closure Government MedicalLink NativeDispatch RunSelected Settlement StageHook; do
    cp "$src/$name.py" "$out/"
done
for name in AgentYear CashBridge; do
    patch --batch --forward -d "$out" -p0 < "$delivery/Code/$name.patch"
done
cp "$delivery/Code/IncomeProduction.py" "$out/"
