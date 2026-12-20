#!/bin/bash
set -euo pipefail
root=$(realpath "$1")
out=$(realpath -m "$2")
stage=${3:-bank}
cd "$root/workspace"
exec python3 -B "$root/stages/$stage/StageHook.py" --mode OFF --repo ../fiscal-source.git \
  --m213 handoff/claude-m21-3-storage-candidate-check-20261219 --main main \
  --base handoff/rp024-b12-12-integrated-full-series-20261219 \
  --agent handoff/claude-common-economic-agent-foundation-20261219 --runtime runtime \
  --work handoff/chatgpt-native-agent-integration-foundation-20261219 --out "$out"
