#!/bin/sh
# Reproduce all derived results, figures, tables and reports from the fixed inputs.
# Usage: sh Run_All.sh REPO STAGE_B_RESULTS_DIR OUT_DIR
#   REPO              : git checkout that contains commits 9b687e8c56206df5f28eb7eb9b06651f74f46204, 8641866a9012ed76ba093542a41b0cc4a2e6009c, 78572e9691dff59dedf901b4b3f4c7c598197099
#   STAGE_B_RESULTS_DIR: handoff/chatgpt-common-integrated-runner-20261211/Stage_B/Results extracted at 9b687e8c...
#   OUT_DIR           : deliverable directory (layout: Code/ Results/ Figures/ Reports/ Logs/)
set -eu
REPO="$1"; SB="$2"; OUT="$3"; CODE="$OUT/Code"
mkdir -p "$OUT/Results" "$OUT/Figures" "$OUT/Reports" "$OUT/Logs"
python3 -I "$CODE/Aggregate.py" "$SB" "$OUT/Results"
python3 -I "$CODE/Sensitivity.py" "$SB" "$OUT/Results"
python3 -I "$CODE/M20_Compare.py" "$REPO" "$SB" "$OUT/Results"
python3 -I "$CODE/Verify_Integrated.py" "$REPO" "$SB" "$OUT/Results"
python3 -I "$CODE/Figures.py" "$OUT/Results" "$OUT/Figures"
python3 -I "$CODE/Report_Tables.py" "$OUT/Results" > "$OUT/Results/Report_Tables.md"
python3 -I "$CODE/Build_Reports.py" "$CODE/ReportSrc" "$OUT/Results/Report_Tables.md" "$OUT/Reports"
mv "$OUT/Reports/00_Report.md" "$OUT/Report.md"
python3 -I "$CODE/RP024_Items.py" "$OUT"
# Diagnose_Nonconv.py (nonconvergence traces) is run separately: see README_Run.md
