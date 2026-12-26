#!/bin/bash
# M24ac runner. usage: seqac.sh JOBS_FILE [lanes]   job line: TAG POLICY ENV=VAL ... (END=year shortens; ROWMODE=CASH selects the ROW-funding route)
cd /home/claude/m22w
one(){ t=$1; p=$2; shift 2; o=run-x/runs/X_$t; s=/dev/shm/m24ac/X_$t; row=NONE; end=2055
  for a in "$@"; do [[ $a == ROWMODE=* ]] && row=${a#ROWMODE=}; [[ $a == END=* ]] && end=${a#END=}; done
  if [ -e $o ]; then echo "$t already exists" >&2; return 1; fi
  mkdir -p $s; ln -s $s $o; echo "X_$t $p COMMON $row 1 BOTH 0 0 $end A" > cases/$t.txt
  env "$@" bash runcase.sh $t; rm $o; mv $s $o; grep "^$t " times.txt | tail -1; }
export -f one
xargs -a "$1" -d '\n' -n 1 -P ${2:-2} bash -c 'one $0'
echo SEQAC done >> times.txt
