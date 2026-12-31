#!/bin/bash
export TMPDIR=/home/claude/h11/tmp PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
pk=/home/claude/h3/n/engine/m24_v1
S=${STAGE:-/home/claude/h11/st3}
cd $S
for j in "$@"; do bash $pk/Run_Cases.sh $pk/M22 $S jobs/$j.txt /home/claude/h3/inputs_ext 2 >> /home/claude/h11/run_$j.log 2>&1; echo "done $j" >> /home/claude/h11/progress.log; done
