#!/bin/bash
# usage: Apply_Overlay_M24.sh ROOT [--verify]
# ROOT = M22 runtime root AFTER claude-m22-cumulative-integration-20261225/Apply_Overlay.sh and claude-m22-ac-sensitivity-20261225/Apply_Overlay_AC.sh were applied.
# Adds the env-gated candidates SPE_AC_GROWTH (constant technology growth rate), SPE_AC_TECH_SERIES (29 yearly rates) and the read-trace SPE_AC_TRACE / SPE_AC_OPTIONS_DUMP (diagnostic).
# All gates default OFF: with none set, behaviour equals the M23 overlay (checked: X10).
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); root=$(realpath "$1"); stage="$root/stages/bank_cb"
base=$(sha256sum "$stage/AgentYear.py" | cut -d' ' -f1)
new=$(sed -n 2p "$here/Config/Overlay_Ledger_M24.csv" | cut -d, -f3)
[ "$base" = "47dba053b6bbf5bca21bc33471246bb4c85be657cc7cfc2ad06a401f8d85a704" ] || [ "$base" = "$new" ] || { echo "UNEXPECTED_BASE AgentYear.py"; exit 2; }
if [ "${2:-}" != "--verify" ]; then cp "$here/Overlay/AgentYear.py" "$stage/AgentYear.py"; cp "$here/Overlay/AcTrace.py" "$stage/AcTrace.py"; fi
for f in AgentYear.py AcTrace.py; do
  want=$(grep "^$f," "$here/Config/Overlay_Ledger_M24.csv" | cut -d, -f3); cur=$(sha256sum "$stage/$f" | cut -d' ' -f1)
  [ "$cur" = "$want" ] && echo "OK $f" || echo "DIFF $f"; done
