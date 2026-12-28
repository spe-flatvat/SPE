#!/bin/bash
# usage: run_batch.sh PKG ROOT M24AT_DELIVERY OUT_DIR JOBS_FILE     (2 lanes)
# A finished case is linked into OUT_DIR/Raw/<tag>, committed and pushed at once; finished cases are skipped on re-run.
# A failed case keeps its logs and partial output (Logs/failed_attempts, Raw_failed_attempts) and is not marked done.
set -uo pipefail
export PKG=$1 ROOT=$2 AT=$3 OUT=$4
export REPO=$(git -C "$OUT" rev-parse --show-toplevel) PYTHONWARNINGS=ignore
mkdir -p "$ROOT/jobs" "$OUT/Raw" "$OUT/Logs/cases" "$OUT/Logs/failed_attempts"
one(){ line=$1; t=${line%% *}
  [ -e "$OUT/Logs/cases/$t.done" ] && return 0
  while [ $(awk '/MemAvailable/{print $2}' /proc/meminfo) -lt 1500000 ]; do sleep 20; done
  printf '%s\n' "$line" > "$ROOT/jobs/$t.txt"
  r=$(bash "$AT/Repro_Code/repro.sh" "$PKG" "$ROOT" "$ROOT/jobs/$t.txt" "$AT/Config" 1 2>&1); echo "$(date +%T) $r"
  run="$ROOT/runs/X_$t"; exe=$(ls "$run"/job/staged/*/Execution.log 2>/dev/null | head -1)
  last=$(tail -n 1 "$run/Kernel_ON_Annual.csv" 2>/dev/null | cut -d, -f1)
  if [[ $r == *"exit=0 "* && $last == 2055 ]]; then
    mkdir -p "$OUT/Raw/$t"; cp -al "$run"/*.csv "$OUT/Raw/$t/"
    { printf '%s\n' "$r"; cat "$ROOT/logs/driver_$t.log"; echo "--- solver log ---"; [ -n "$exe" ] && cat "$exe"; } > "$OUT/Logs/cases/$t.log"
    printf '%s\n' "$r" > "$OUT/Logs/cases/$t.done"
  else
    n=$(date +%s); f="$OUT/Logs/failed_attempts/$t.$n.log"
    { printf '%s last_year=%s\n' "$r" "$last"; cat "$ROOT/logs/driver_$t.log"; [ -n "$exe" ] && cat "$exe"; } > "$f"
    if ls "$run"/*.csv >/dev/null 2>&1; then mkdir -p "$OUT/Raw_failed_attempts/$t.$n"; cp -al "$run"/*.csv "$OUT/Raw_failed_attempts/$t.$n/"; fi
    mv "$run" "$run.failed_$n"
  fi
  flock "$ROOT/persist.lock" bash "$OUT/Code/persist.sh" "$t"
  return 0; }
export -f one
for pass in 1 2; do xargs -a "$5" -d '\n' -n 1 -P 2 bash -c 'one "$0"'; done
echo BATCH_DONE
