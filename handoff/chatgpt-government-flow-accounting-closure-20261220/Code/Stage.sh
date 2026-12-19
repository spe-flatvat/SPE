#!/bin/bash
set -euo pipefail
source=$(realpath "$1")
deliver=$(realpath "$2")
out=$3
mkdir "$out"
for name in AgentYear CashBridge Closure MedicalLink NativeDispatch RunSelected Settlement StageHook; do
    cp "$source/$name.py" "$out/"
done
for name in AgentYear CashBridge; do
    patch --batch --forward -d "$out" -p0 < "$deliver/Code/$name.patch"
done
cp "$deliver/Code/Government.py" "$out/"
