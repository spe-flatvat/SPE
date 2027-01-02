#!/bin/bash
# batch26.sh <stage dir> <job files (absolute)>...: install the research stage, run, restore the official stage.
O=/home/claude/h18/cand/handoff/chatgpt-v7-final-execution-20261231/Runtime/bank_cb
export OMP_NUM_THREADS=1
S=$1; shift
cd /home/claude/h18/rt
mkdir -p /dev/shm/m26b/runs
mv runs runs_prev && ln -s /dev/shm/m26b/runs runs
cp "$S"/*.py stages/bank_cb/
for j in "$@"; do
  bash /home/claude/h33/ref/run.sh "$j" 2 > "${j%.txt}.log" 2>&1 || true
  echo "done $j"; cat "${j%.txt}.log"
done
cp $O/*.py stages/bank_cb/; rm -f stages/bank_cb/M25*.py stages/bank_cb/M26*.py; rm -rf stages/bank_cb/__pycache__
diff -rq $O stages/bank_cb && echo stage-restored
rm runs && mv runs_prev runs && (cd fiscal-source.git && GIT_DIR=. /usr/bin/git worktree prune)
