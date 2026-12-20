#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
mkdir "$2"
cp "$1"/*.py "$2"
for f in AgentYear CashBridge Finance NativeROW; do
    patch -d "$2" -p0 < "$d/$f.patch"
done
