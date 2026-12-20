#!/bin/bash
set -euo pipefail
bank=$(realpath "$1")
out=$(realpath -m "$2")
own=$(cd "$(dirname "$0")" && pwd)
test ! -e "$out"
cp -a "$bank" "$out"
for name in AgentYear CashBridge AssetIncome; do
  patch --batch --forward -d "$out" -p0 < "$own/$name.patch"
done
cp "$own"/{NativeHousehold.py,household.py,Household_Parameters.json} "$out/"
