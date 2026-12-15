#!/bin/sh
# Usage: sh Run_All_Checks.sh REPO(full clone with fixed Commits) B9_DIR B3_DIR OUT_DIR RAW_DIR REBUILD_DIR CHROME
# B9_DIR: extracted B9 originals (git archive of 9ce5e961...), B3_DIR: extracted B3 originals (a2a1e595...), RAW_DIR: Run.py outputs (raw/A, raw/C parents), REBUILD_DIR: Build.py output.
set -e
REPO=$1; B9=$2; B3=$3; OUT=$4; RAW=$5; REB=$6
HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$OUT/Results" "$OUT/Logs" "$OUT/UI"
python3 -I "$HERE/Check_Fixed_Inputs.py" "$B9" "$REPO" "$OUT/Results" > "$OUT/Logs/Check_Fixed_Inputs.log" 2>&1
python3 -I "$HERE/Check_Folder_Manifests.py" "$REPO" "$OUT/Results" > "$OUT/Logs/Check_Folder_Manifests.log" 2>&1
python3 -I "$HERE/Compare_Rerun.py" "$B9" "$REB" "$OUT/Results" > "$OUT/Logs/Compare_Rerun.log" 2>&1
python3 -I "$HERE/Check_B9.py" "$B9" "$B3" "$REPO" "$OUT/Results" > "$OUT/Logs/Check_B9_part1.log" 2>&1
python3 -I "$HERE/Check_B9_part2.py" "$B9" "$B3" "$REPO" "$OUT/Results" > "$OUT/Logs/Check_B9_part2.log" 2>&1
python3 -I "$HERE/Check_B9_part3.py" "$B9" "$RAW" "$OUT/Results" "$B3" > "$OUT/Logs/Check_B9_part3.log" 2>&1
python3 -I "$HERE/Browser_Check_B9.py" "$B9" "$OUT/UI" > "$OUT/Logs/Browser_Check_B9.log" 2>&1
