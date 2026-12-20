#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
test ! -e "$2"
cp -a "$1" "$2"
for f in AgentYear NativeCredit fin_credit; do
    patch --batch --forward -d "$2" -p0 < "$d/$f.patch"
done
cp "$d"/{NativeLiquidity,claude_cb_liquidity}.py "$2/"
