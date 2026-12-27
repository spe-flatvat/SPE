#!/bin/bash
# M24at resumable batch.  usage: run_batch.sh PKG_DIR ROOT DELIVERY_DIR [lanes]
#   ROOT: made by PKG_DIR/Setup.sh, with stages/bank_cb replaced by DELIVERY_DIR/Runtime/bank_cb.
# One case = one job line of Config/Jobs.txt. Raw outputs are never removed: ROOT/runs/X_<tag> stays, and its CSVs are
# linked into DELIVERY_DIR/Raw/<tag>. With PERSIST=git (DELIVERY_DIR inside a checked-out work branch) each finished case is
# committed and pushed at once. A case that already has DELIVERY_DIR/Logs/cases/<tag>.done is skipped; a run directory left by
# an interrupted case is renamed to .partial_<time> and kept.
set -uo pipefail
export PKG=$(realpath "$1") ROOT=$(realpath "$2") DEL=$(realpath "$3") PERSIST=${PERSIST:-none}
mkdir -p "$ROOT/jobs" "$DEL/Raw" "$DEL/Logs/cases"
one(){ line=$1; t=${line%% *}
  [ -e "$DEL/Logs/cases/$t.done" ] && return 0
  [ -e "$ROOT/runs/X_$t" ] && mv "$ROOT/runs/X_$t" "$ROOT/runs/X_$t.partial_$(date +%s)"
  printf '%s\n' "$line" > "$ROOT/jobs/$t.txt"
  r=$(bash "$DEL/Repro_Code/repro.sh" "$PKG" "$ROOT" "$ROOT/jobs/$t.txt" "$DEL/Config" 1); echo "$(date +%T) $r"
  mkdir -p "$DEL/Raw/$t"
  for f in "$ROOT/runs/X_$t"/*.csv; do [ -e "$f" ] && { cp -al "$f" "$DEL/Raw/$t/" 2>/dev/null || cp -a "$f" "$DEL/Raw/$t/"; }; done
  cp "$ROOT/logs/driver_$t.log" "$DEL/Logs/cases/$t.log" 2>/dev/null
  printf '%s\n' "$r" > "$DEL/Logs/cases/$t.done"
  [ "$PERSIST" = git ] && flock "$ROOT/persist.lock" bash "$DEL/Repro_Code/persist.sh" "$DEL" "$t"
  return 0; }
export -f one
xargs -a "${JOBS:-$DEL/Config/Jobs.txt}" -d '\n' -n 1 -P "${4:-2}" bash -c 'one "$0"'
echo BATCH_DONE
