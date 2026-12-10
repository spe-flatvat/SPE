#!/usr/bin/env bash
# Reproduce every computed file of this deliverable (hand-authored: Sources/Cap_Origin_Trace.csv, Policy_Text_Fiscal_Map.csv, Account_Definition_Bridge.csv).
# Usage: bash Run_All.sh REPO SCRATCH_DIR OUT_DIR
#   REPO        git checkout containing the pinned commits (needs network-free access to: M20 8641866a, C4.3 ceb73d8a, Work 656fe2b9 / 3403c001, capital 5fa8272d, risk e6419dff, audit addec5990)
#   SCRATCH_DIR empty directory for the pinned C4.1 macro worker staging (about 600 MB, git worktree of the model tree)
#   OUT_DIR     deliverable directory (receives Sources/ Results/ ; Code/ is this directory)
set -euo pipefail
REPO=$(realpath "$1"); SCRATCH=$(realpath -m "$2"); OUT=$(realpath -m "$3"); CODE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$OUT/Sources" "$OUT/Results" "$SCRATCH" "$OUT/Results/Recovery_Runs"
[ -f "$OUT/Sources/Cap_Origin_Trace.csv" ] || { echo "hand-authored Sources/*.csv must be present in $OUT/Sources"; exit 2; }
python3 -I "$CODE/Build_Source_Table.py" "$OUT/Sources/Primary_Source_Table.csv"
python3 -I "$CODE/Reference_Ratios.py" "$OUT/Sources/Primary_Source_Table.csv" "$OUT/Results/Reference_Ratios.csv" > /dev/null
python3 -I "$CODE/Reference_Summary.py" "$OUT/Sources/Primary_Source_Table.csv" "$OUT/Results/Reference_Fiscal_Summary.csv" > /dev/null
python3 -I "$CODE/Peacetime_Frames.py" "$REPO" x "$OUT/Results"
(cd "$CODE" && python3 -B Run_Recovery_Frames.py "$REPO" "$SCRATCH" "$OUT/Results/Recovery_Runs")
python3 -I "$CODE/Recovery_Frame_Accounts.py" "$REPO" "$OUT/Results/Recovery_Runs" "$OUT/Results"
python3 -I "$CODE/Verify.py" "$REPO" "$OUT" "$OUT/Results/Recovery_Runs"
python3 -I "$CODE/Report_Tables.py" "$OUT" > "$OUT/Results/Report_Tables.md"
