#!/bin/bash
# M24aq resumable batch.  usage: run_batch.sh PKG_DIR ROOT DELIVERY_DIR STORE_DIR [lanes]
# Each finished run is reduced at once to STORE_DIR (<tag>.pkl.gz tables, <tag>.check.json checks and CSV hashes) and its raw
# output is then removed, so a batch interrupted by a restart continues with the runs that are not yet in STORE_DIR.
# A run that does not finish leaves <tag>.failed.json and its raw output; it is never counted as a normal result.
set -euo pipefail
export PKG=$(realpath "$1") ROOT=$(realpath "$2") DEL=$(realpath "$3") STORE=$(realpath "$4")
mkdir -p "$ROOT/jobs" "$STORE"
one(){ line=$1; t=${line%% *}
  [ -e "$STORE/$t.check.json" ] && return 0
  rm -rf "$ROOT/runs/X_$t"
  printf '%s\n' "$line" > "$ROOT/jobs/$t.txt"
  r=$(bash "$DEL/Repro_Code/repro.sh" "$PKG" "$ROOT" "$ROOT/jobs/$t.txt" "$DEL/Config" 1); echo "$r"
  case $r in
    *" exit=0 "*) if python3 -I -B "$DEL/Code/analyze_aq.py" extract "$ROOT/runs" "$t" "$STORE" \
                   && python3 -I -B "$DEL/Code/checks_aq.py" one "$ROOT/runs" "$t" "$STORE"
                  then rm -rf "$ROOT/runs/X_$t"; else echo "$t POSTPROCESS_FAILED"; fi ;;
    *) printf '{"tag":"%s","driver":"%s"}\n' "$t" "$r" > "$STORE/$t.failed.json" ;;
  esac; }
export -f one
xargs -a "$DEL/Config/Jobs.txt" -d '\n' -n 1 -P "${5:-2}" bash -c 'one "$0"'
