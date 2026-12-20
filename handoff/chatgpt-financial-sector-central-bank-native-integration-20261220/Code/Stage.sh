#!/bin/bash
set -euo pipefail
fixed=$(realpath "$1")
out=$2
this=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
cp -R "$fixed" "$out"
for n in AgentYear NativeGov CashBridge NativeAsset NativeCredit; do
    patch --batch --forward -d "$out" -p0 < "$this/$n.patch"
done
cp "$this"/{NativeSector,fin_sector}.py "$out/"
