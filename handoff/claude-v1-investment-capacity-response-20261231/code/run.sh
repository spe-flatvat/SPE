#!/bin/bash
export TMPDIR=/home/claude/h13/tmp PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
pk=/home/claude/h3/n/engine/m24_v1
S=/home/claude/h13/st5
cd $S
for j in "$@"; do bash $pk/Run_Cases.sh $pk/M22 $S jobs/$j.txt /home/claude/h3/inputs_ext 2 >> /home/claude/h13/run_$j.log 2>&1; echo "done $j $(date +%T)" >> /home/claude/h13/progress.log; done
