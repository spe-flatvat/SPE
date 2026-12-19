#!/bin/bash
set -euo pipefail
previous=$(realpath "$1")
delivery=$(realpath "$2")
destination=$3
mkdir "$destination"
cp "$previous"/*.py "$destination/"
for name in AgentYear CashBridge; do
    patch --batch --forward -d "$destination" -p0 < "$delivery/Code/$name.patch"
done
cp "$delivery"/Code/{NativeProperty,ext_income,ext_income_api}.py "$destination/"
