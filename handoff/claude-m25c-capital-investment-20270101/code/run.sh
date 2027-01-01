#!/usr/bin/env bash
set -euo pipefail
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 GIT_DIR=/home/claude/h18/rt/fiscal-source.git
bash /home/claude/h18/m24/engine/m24_v1/Run_Cases.sh /home/claude/h18/m24/engine/m24_v1/M22 /home/claude/h18/rt "$1" /home/claude/h18/cand/handoff/chatgpt-v7-final-execution-20261231/inputs "${2:-2}"
