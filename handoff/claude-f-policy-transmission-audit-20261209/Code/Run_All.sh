#!/bin/sh
# Usage: sh Run_All.sh C42_RUNTIME_DIR C42_FIXED_DIR CAPITAL_FIXED_DIR OUT_RESULTS_DIR   (OUT must be a fresh empty dir)
set -e
D=$(dirname "$0")
python3 -I "$D/Extract_F_Inputs.py" "$1" "$4"
python3 -I "$D/F_Transmission.py" "$2" "$4"
python3 -I "$D/Recovery_Funding.py" "$3" "$4"
python3 -I "$D/F_Bounds.py" "$4"
[ -f "$4/F_Connection_Audit.csv" ] || cp "$D/../Results/F_Connection_Audit.csv" "$4/F_Connection_Audit.csv"  # authored table (not generated)
python3 -I "$D/Verify.py" "$4"
