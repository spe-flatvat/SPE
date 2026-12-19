set -u
export PATH=/home/claude/b11/shim:$PATH
cd /home/claude/b25
D=/home/claude/b25/T14/handoff/rp024-b12-14-crisis-financing-integration-20261219
START=$(date +%s)
python3 -B $D/Run_Financing.py --b1212 /home/claude/b22/T/handoff/rp024-b12-12-integrated-full-series-20261219 --engine /home/claude/b11/Tfix --cache /home/claude/b11/w/cache --trees /home/claude/b11/w/trees --fixed /home/claude/b21/T/handoff/rp024-b12-11-investment-self-induction-20261219 --work run > run.log 2>&1
echo "run_done rc=$? $(( $(date +%s)-START ))" >> go.out
