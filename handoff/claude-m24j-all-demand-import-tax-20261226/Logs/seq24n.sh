#!/bin/bash
# M24j runner: two lanes; each run's work folder is in memory (/dev/shm), outputs are moved to disk afterwards.
# usage: seq24n.sh JOBS_FILE [lanes]
cd /home/claude/m22w
one(){ t=$1; p=$2; shift 2; o=run-x/runs/X_$t; s=/dev/shm/m24j/X_$t
  if [ -e $o ]; then echo "$t already exists" >&2; return 1; fi
  mkdir -p $s; ln -s $s $o; echo "X_$t $p COMMON NONE 1 BOTH 0 0 2055 A" > cases/$t.txt
  env "$@" bash runcase.sh $t; [ -f $s/job/Jobs.json ] && rm -r -- $s/job; rm $o; mv $s $o; }
export -f one
xargs -a "$1" -d '\n' -n 1 -P ${2:-2} bash -c 'one $0'
echo SEQ24N done >> times.txt
