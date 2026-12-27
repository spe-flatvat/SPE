#!/bin/bash
# Diagnostic batch (post-M24).  usage: run_diag.sh PKG ROOT M24AT_DELIVERY OUT_DIR [lanes]
# One job = one line of OUT_DIR/Config/Diagnostic_Jobs.txt (M24at job line plus one diagnostic switch).
# Each finished case is copied to OUT_DIR/Raw/<tag>, committed and pushed at once.  Nothing is deleted.
set -uo pipefail
export PKG=$1 ROOT=$2 AT=$3 OUT=$4
export REPO=$(git -C "$OUT" rev-parse --show-toplevel)
export PYTHONWARNINGS=ignore
mkdir -p "$ROOT/jobs" "$OUT/Raw" "$OUT/Logs/cases"
one(){ line=$1; t=${line%% *}
  [ -e "$OUT/Logs/cases/$t.done" ] && return 0
  printf '%s\n' "$line" > "$ROOT/jobs/$t.txt"
  r=$(bash "$AT/Repro_Code/repro.sh" "$PKG" "$ROOT" "$ROOT/jobs/$t.txt" "$AT/Config" 1 2>&1); echo "$(date +%T) $r"
  mkdir -p "$OUT/Raw/$t"; cp "$ROOT/runs/X_$t"/*.csv "$OUT/Raw/$t/" 2>/dev/null
  cp "$ROOT/logs/driver_$t.log" "$OUT/Logs/cases/$t.log" 2>/dev/null
  printf '%s\n' "$r" > "$OUT/Logs/cases/$t.done"
  flock "$ROOT/persist.lock" bash "$OUT/Code/persist.sh" "$t"
  return 0; }
export -f one
xargs -a "$OUT/Config/Diagnostic_Jobs.txt" -d '\n' -n 1 -P "${5:-2}" bash -c 'one "$0"'
echo BATCH_DONE
