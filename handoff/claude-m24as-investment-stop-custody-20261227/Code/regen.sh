#!/bin/bash
# M24as raw-output regeneration from the fixed M24ar code. Keeps each raw directory and compares with Raw_Run_Hashes.csv.
set -uo pipefail
W=/dev/shm/as
export P=$W/pkg/handoff/chatgpt-m22-integrated-runtime-20261224 D=$W/del/handoff/claude-m24ar-final-comparison-20261227 ROOT=$W/root W
mkdir -p $ROOT/jobs $W/raw $W/verify
one(){ line=$1; t=${line%% *}
  [ -e "$W/verify/$t.json" ] && return 0
  rm -rf "$ROOT/runs/X_$t"; printf '%s\n' "$line" > "$ROOT/jobs/$t.txt"
  r=$(bash "$D/Repro_Code/repro.sh" "$P" "$ROOT" "$ROOT/jobs/$t.txt" "$D/Config" 1); echo "$r"
  python3 -I -B $W/verify_one.py "$t" "$r"; }
export -f one
python3 -I -B - <<'PY' > $W/order.txt
from pathlib import Path
L=[l for l in Path('/dev/shm/as/del/handoff/claude-m24ar-final-comparison-20261227/Config/Jobs.txt').read_text().splitlines() if l.split()[0]!='GM_PZ_PS4_N3']
pri=['GM_PZ_P_','G0_PZ_P_','GM_NA_P_','GM_TW_P_','GM_CP_P_','GM_PZ_M_','G0_','GM_']
L.sort(key=lambda l: next(i for i,p in enumerate(pri) if l.startswith(p)))
print('\n'.join(L))
PY
xargs -a $W/order.txt -d '\n' -n 1 -P 2 bash -c 'one "$0"'
echo REGEN_DONE
