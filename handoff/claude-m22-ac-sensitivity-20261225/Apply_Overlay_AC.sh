#!/bin/bash
# usage: Apply_Overlay_AC.sh ROOT [--verify]
# ROOT = M22 runtime root (9a968817 package) AFTER claude-m22-cumulative-integration-20261225/Apply_Overlay.sh was applied.
# Adds the route selector SPE_AC_ROUTE (default C_NEGATIVE_M05 = unchanged behaviour) to three stage files. base_sha256 = state after the cumulative overlay.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); root=$(realpath "$1"); stage="$root/stages/bank_cb"
tail -n +2 "$here/Config/Overlay_Ledger_AC.csv" | while IFS=, read f base new; do
  cur=$(sha256sum "$stage/$f" | cut -d' ' -f1); if [ "$cur" != "$base" ] && [ "$cur" != "$new" ]; then echo "UNEXPECTED_BASE $f"; exit 2; fi
done
if [ "${2:-}" != "--verify" ]; then
  tail -n +2 "$here/Config/Overlay_Ledger_AC.csv" | while IFS=, read f base new; do cp "$here/Overlay/$f" "$stage/$f"; done
fi
tail -n +2 "$here/Config/Overlay_Ledger_AC.csv" | while IFS=, read f base new; do
  cur=$(sha256sum "$stage/$f" | cut -d' ' -f1); [ "$cur" = "$new" ] && echo "OK $f" || echo "DIFF $f"; done
