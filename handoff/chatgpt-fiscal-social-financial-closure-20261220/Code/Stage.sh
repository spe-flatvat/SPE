#!/bin/bash
# Use a private staging copy of the verified predecessor code.
set -euo pipefail
prior=$(realpath "$1")
closure=$(realpath "$2")
destination=$3
mkdir "$destination"
for module in AgentYear CashBridge NativeDispatch StageHook RunSelected Settlement MedicalLink; do
    cp "$prior/Code/$module.py" "$destination/"
done
for module in AgentYear CashBridge NativeDispatch; do
    patch --batch --forward -d "$destination" -p0 < "$closure/Code/$module.patch"
done
cp "$closure/Code/Closure.py" "$destination/"
