#!/bin/sh
# Usage: sh Run_All_Checks_F1.sh REPO WORK OUT      (1 job at a time; no parallelism)
#  REPO: full clone containing all pinned commits;  WORK: my re-execution of the delivered Run_F1.py (WORK/native/<job>...)
#  OUT : output dir (Results/, Logs/, _fixed/).  Environment variable CACHE: fixed-byte cache; TREES not needed here.
#  If raw.githubusercontent.com is blocked, put the curl shim (Code/Env_curl_shim.sh as `curl`) first in PATH (it calls /usr/bin/git absolutely).
set -e
REPO=$1; WORK=$2; OUT=$3; C=$(cd "$(dirname "$0")" && pwd)
X=$OUT/_fixed; R=$OUT/Results; L=$OUT/Logs; mkdir -p $X $R $L
ex() { mkdir -p "$X/$1"; git -C "$REPO" archive "$2:$3" | tar -x -C "$X/$1"; }
ex F 876c7e14d3b57adda141117e413edaa4f004bf22 handoff/rp024-b11-f1-limited-fix-20261218
ex T 3357cf16337a575635fbfd8dbcb4204b20fb874e handoff/rp024-b11-4-integrated-full-series-20261218
ex DIAG 7d3ff905d08bf3d4d4d97d742b25802bc0a3558f handoff/rp024-b11-f1-f3-causal-diagnosis-20261218
ex B105 e841d10f4fe7cec66b3bd996be29101a9c3ab445 handoff/rp024-b10-5-integrated-full-series-20261216
mkdir -p "$OUT/tmp"
run() { name=$1; shift; python3 -I "$@" > "$L/$name.log" 2>&1 || echo "step $name exited non-zero (see log)"; }
run part1 $C/Check_F1_part1.py "$REPO" $X/F $X/T $X/DIAG $R
run part2 $C/Check_F1_part2.py $X/F $X/T $R
run part3 $C/Check_F1_part3.py $X/F $X/T "$WORK" $R
run part4 $C/Check_F1_part4.py $X/F $X/T $R
run part5 $C/Check_F1_part5.py $X/F $X/B105 $R
python3 -B $C/Regenerate_Compare_F1.py $X/F $X/T "${CACHE:-$WORK/../../b11/w/cache}" "$WORK" $X/DIAG $X/T $R "$OUT/tmp" > "$L/regen.log" 2>&1 || echo "regen step exited non-zero (see log)"
python3 -I $C/Merge_Checks_F1.py $R
