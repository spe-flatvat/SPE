#!/bin/bash
# build.sh <output stage folder>: official stage copy + research patches in the fixed order (M-25f code folder)
set -e
rm -rf "${1:?}"; cp -r /home/claude/h18/cand/handoff/chatgpt-v7-final-execution-20261231/Runtime/bank_cb "$1"
cd /home/claude/h35/code
for p in apply_m25b.py apply_m25a_e.py apply_m25c.py apply_m25d.py apply_m25e.py apply_m25f.py; do python3 -I -B $p "$1" >/dev/null; done
