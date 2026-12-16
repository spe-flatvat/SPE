#!/bin/sh
cd /home/claude/b10/repo
D=/home/claude/b10/T; B104=/home/claude/b10/B104; W=/home/claude/b10/w
ts(){ date +%s; }
rep(){ for mode in OFF ON; do s=$(ts); python3 -B $B104/Run.py --repo . --scratch $W/cache --out $W/representative/$mode --mode $mode > $W/representative/$mode.log 2>&1; echo "rep $mode rc=$? $(( $(ts)-s ))s" >> $W/times.log; done; }
b105(){ for route in A_NEGATIVE_M05 C_NEGATIVE_M05 C_BASE_1PCT; do for mode in OFF ON; do s=$(ts); python3 -B $D/Run.py --repo . --scratch $W/cache --path $route --mode $mode --out $W/runs/${route}_$mode > $W/runs/${route}_$mode.log 2>&1; echo "$route $mode rc=$? $(( $(ts)-s ))s" >> $W/times.log; done; s=$(ts); python3 -B $D/Run.py --repo . --scratch $W/cache --path $route --mode OFF --vat-off --out $W/runs/${route}_VAT > $W/runs/${route}_VAT.log 2>&1; echo "$route VAT rc=$? $(( $(ts)-s ))s" >> $W/times.log; done; }
rep & b105 & wait
echo ALLDONE >> $W/times.log
