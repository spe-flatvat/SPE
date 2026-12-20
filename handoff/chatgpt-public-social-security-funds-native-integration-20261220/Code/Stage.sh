#!/bin/bash
set -euo pipefail
fixed=$(realpath "$1")
out=$2
this=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
cp -R "$fixed" "$out"
for file in AgentYear CashBridge; do
    patch --batch --forward -d "$out" -p0 < "$this/$file.patch"
done
cp "$this"/{NativeSS,ss_funds}.py "$out/"
