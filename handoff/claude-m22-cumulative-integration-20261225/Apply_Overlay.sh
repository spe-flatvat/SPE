#!/bin/bash
# usage: Apply_Overlay.sh ROOT [--verify]
# ROOT = runtime root prepared by the M22 package (9a968817, Setup.sh). Replaces/adds the cumulative bank_cb overlay files after checking original SHAs.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); root=$(realpath "$1"); stage="$root/stages/bank_cb"; bad=0
tail -n +2 "$here/Config/Overlay_Ledger.csv" | while IFS=, read f orig new; do
  if [ "$orig" != "NONE" ]; then cur=$(sha256sum "$stage/$f" | cut -d' ' -f1); if [ "$cur" != "$orig" ] && [ "$cur" != "$new" ]; then echo "UNEXPECTED_BASE $f"; exit 2; fi; fi
done
if [ "${2:-}" != "--verify" ]; then
  tail -n +2 "$here/Config/Overlay_Ledger.csv" | while IFS=, read f orig new; do cp "$here/Overlay/$f" "$stage/$f"; done
fi
tail -n +2 "$here/Config/Overlay_Ledger.csv" | while IFS=, read f orig new; do
  cur=$(sha256sum "$stage/$f" | cut -d' ' -f1); [ "$cur" = "$new" ] && echo "OK $f" || echo "DIFF $f"; done
