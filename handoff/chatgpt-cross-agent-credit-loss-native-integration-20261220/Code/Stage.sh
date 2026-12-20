#!/bin/bash
set -euo pipefail
prior=$(realpath "$1")
out=$(realpath -m "$2")
own=$(cd "$(dirname "$0")" && pwd)
test ! -e "$out"
cp -a "$prior" "$out"
for name in AgentYear NativeCredit NativeExternal fin_credit; do
  patch --batch --forward -d "$out" -p0 < "$own/$name.patch"
done
cp "$own"/{NativeLoss.py,credit_loss.py,Loss_Config.json} "$out/"
