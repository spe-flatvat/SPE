#!/bin/bash
# batch.sh: install the research stage once, run the job files in order, keep each result, restore the official stage
O=/home/claude/h18/cand/handoff/chatgpt-v7-final-execution-20261231/Runtime/bank_cb
export OMP_NUM_THREADS=1
cp /dev/shm/m33_stage/e/*.py /home/claude/h18/rt/stages/bank_cb/
cd /home/claude/h18/rt
for j in "$@"; do
  bash /home/claude/h33/ref/run.sh "$j" 2 > "${j%.txt}.log" 2>&1 || true
  echo "done $j"
done
cp $O/*.py stages/bank_cb/; rm -f stages/bank_cb/M25*.py; rm -rf stages/bank_cb/__pycache__
diff -rq $O stages/bank_cb && echo stage-restored
