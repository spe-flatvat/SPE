#!/bin/sh
cd /home/claude/b3/code
for m in BASE FACILITY FEEDBACK; do
  echo "START $m $(date -u +%FT%TZ)" >> /home/claude/b3/run_all.log
  python3 -B Run.py --repo /home/claude/spe --scratch /home/claude/b3/scr --out /home/claude/b3/raw/$m --model $m >> /home/claude/b3/run_$m.log 2>&1
  echo "END $m rc=$? $(date -u +%FT%TZ)" >> /home/claude/b3/run_all.log
done
