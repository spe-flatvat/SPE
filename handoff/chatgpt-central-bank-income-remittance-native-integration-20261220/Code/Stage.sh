#!/bin/bash
set -euo pipefail
fixed=$(realpath "$1")
out=$2
this=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
cp -R "$fixed" "$out"
for n in AgentYear CashBridge NativeCredit; do
 patch --batch --forward -d "$out" -p0 < "$this/$n.patch"
done
cp "$this"/{NativeCB,central_bank}.py "$out/"
