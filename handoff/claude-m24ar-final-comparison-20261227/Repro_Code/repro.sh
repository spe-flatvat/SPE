#!/bin/bash
# M24ar portable runner (M24ah).  usage: repro.sh PKG_DIR ROOT JOBS_FILE INPUT_DIR [lanes]
#   PKG_DIR   handoff/chatgpt-m22-integrated-runtime-20261224 (fixed M22 package)
#   ROOT      directory created by PKG_DIR/Setup.sh, with stages/bank_cb replaced by this delivery's Runtime/bank_cb
#   JOBS_FILE lines "TAG POLICY ENV=VAL ..."   ({INPUT} is replaced by INPUT_DIR; TAXCOL= / END= / ROWMODE= are read here)
set -euo pipefail
export PKG=$(realpath "$1") ROOT=$(realpath "$2") INPUT=$(realpath "$4")
jobs=$(realpath "$3")
mkdir -p "$ROOT/logs" "$ROOT/runs"
one(){ t=$1; p=$2; shift 2; row=NONE; end=2055; tax=COMMON; e=()
  for a in "$@"; do a=${a//\{INPUT\}/$INPUT}; e+=("$a"); [[ $a == ROWMODE=* ]] && row=${a#ROWMODE=}; [[ $a == END=* ]] && end=${a#END=}; [[ $a == TAXCOL=* ]] && tax=${a#TAXCOL=}; done
  [ -e "$ROOT/runs/X_$t" ] && { echo "$t already exists" >&2; return 1; }
  c=$(mktemp); echo "X_$t $p $tax $row 1 BOTH 0 0 $end A" > "$c"; s=$(date +%s); rc=0
  env "${e[@]}" bash "$PKG/Run.sh" "$ROOT" "$c" > "$ROOT/logs/driver_$t.log" 2>&1 || rc=$?
  rm -f "$c"; echo "$t exit=$rc sec=$(( $(date +%s)-s ))"; }
export -f one
xargs -a "$jobs" -d '\n' -n 1 -P "${5:-2}" bash -c 'one $0'
