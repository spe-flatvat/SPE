#!/bin/bash
# stage.sh <jobs> <parallel> <log>: install the research stage, run, restore the official stage
export OMP_NUM_THREADS=1
cp /dev/shm/m33_stage/e/*.py /home/claude/h18/rt/stages/bank_cb/
cd /home/claude/h18/rt
bash /home/claude/h33/ref/run.sh "$1" "$2" > "$3" 2>&1 || true
cp /home/claude/h18/cand/handoff/chatgpt-v7-final-execution-20261231/Runtime/bank_cb/*.py stages/bank_cb/; rm -f stages/bank_cb/M25*.py; rm -rf stages/bank_cb/__pycache__
diff -rq /home/claude/h18/cand/handoff/chatgpt-v7-final-execution-20261231/Runtime/bank_cb stages/bank_cb && echo stage-restored
cat "$3"
