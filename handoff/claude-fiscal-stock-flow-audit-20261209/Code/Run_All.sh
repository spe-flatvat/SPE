#!/bin/sh
# Re-run the whole fiscal audit calculation from an existing isolated C4.2 launcher run.
# Usage: sh Run_All.sh RUNTIME_DIR CAPITAL_FIXED_DIR C42_FIXED_DIR OUT_DIR
# RUNTIME_DIR      = <scratch>/<stamp>/runtime of a C4.2 Launch.py run (contains COMMON_CELL/COMMON_FLAT/NONE with gfs/ and traces/)
# CAPITAL_FIXED_DIR= handoff/chatgpt-capital-recovery-addon-20261207 (commit 5fa8272d)
# C42_FIXED_DIR    = handoff/chatgpt-c4-2-household-distribution-20261208 (commit cd7590c2)
set -eu
RT="$1"; CAP="$2"; FIX="$3"; OUT="$4"; HERE="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$OUT" "$OUT/../Logs"
LOG="$OUT/../Logs"
python3 -I "$HERE/Extract_Fiscal_Inputs.py" "$RT" "$OUT"                      > "$LOG/01_extract.log" 2>&1
python3 -I "$HERE/Verify_Inputs_Against_Fixed.py" "$OUT" "$FIX" "$OUT/Verification_Inputs_vs_Fixed.json" > "$LOG/02_inputs_vs_fixed.log" 2>&1
python3 -I "$HERE/Run_Overlay.py" "$OUT" "$CAP"                               > "$LOG/03_overlay.log" 2>&1
python3 -I "$HERE/Build_Bridges.py" "$OUT"                                    > "$LOG/04_bridges.log" 2>&1
python3 -I "$HERE/Build_Parameter_Basis.py" "$OUT"                            > "$LOG/05_parameter_basis.log" 2>&1
python3 -I "$HERE/Analyze_Capital_Link.py" "$OUT" "$CAP"                      > "$LOG/06_capital_link.log" 2>&1
python3 -I "$HERE/Verify_Fiscal.py" "$OUT" "$CAP" "$OUT/Verification.json"    > "$LOG/07_verify.log" 2>&1
cat "$LOG"/0*.log | tail -n 40
