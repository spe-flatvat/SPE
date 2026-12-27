#!/bin/bash
# M24an resumable batch.  usage: run_batch.sh PKG_DIR ROOT DELIVERY_DIR STORE_DIR [lanes]
# Each finished run is reduced at once to STORE_DIR (<tag>.pkl.gz tables, <tag>.check.json checks and CSV hashes),
# so a batch interrupted by a restart continues with the runs that are not yet in STORE_DIR.
set -euo pipefail
export PKG=$(realpath "$1") ROOT=$(realpath "$2") DEL=$(realpath "$3") STORE=$(realpath "$4")
mkdir -p "$ROOT/jobs" "$STORE"
one(){ line=$1; t=${line%% *}
  [ -e "$STORE/$t.check.json" ] && return 0
  rm -rf "$ROOT/runs/X_$t"
  printf '%s\n' "$line" > "$ROOT/jobs/$t.txt"
  r=$(bash "$DEL/Repro_Code/repro.sh" "$PKG" "$ROOT" "$ROOT/jobs/$t.txt" "$DEL/Config" 1); echo "$r"
  case $r in *" exit=0 "*) python3 -I -B "$DEL/Code/analyze_an.py" extract "$ROOT/runs" "$t" "$STORE" \
                        && python3 -I -B "$DEL/Code/checks_an.py" one "$ROOT/runs" "$t" "$STORE" ;; esac; }
export -f one
xargs -a "$DEL/Config/Jobs.txt" -d '\n' -n 1 -P "${5:-2}" bash -c 'one "$0"'
