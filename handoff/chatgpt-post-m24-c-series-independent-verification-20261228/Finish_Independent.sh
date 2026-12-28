#!/bin/bash
set -euo pipefail
export PATH="$PWD/post-uv/venv/bin:$PATH"
D=c-source/handoff/claude-post-m24-dividend-financial-structure-20261228
B=post-fixed/handoff/chatgpt-m24at-final-independent-verification-20261228
E=c-delivery
python "$E/Retain_Cases.py" c-run "$E"
python "$E/Check_OFF.py" c-run/runs "$E"
python "$E/Check_C_Series.py" "$D" c-run/runs "$B" "$E"
python "$E/Compare_C_Series.py" "$E" "$B" post-bundle/post post-run/runs
python "$E/Audit_Solver_Years.py" c-run/runs "$E"
python "$E/Compare_Fixed_Solver.py" "$D" "$E"
python "$E/Audit_Wedge_Endpoints.py" "$D" c-run/runs "$E"
python "$E/Compare_Seed.py" "$E"
python "$E/Build_Report.py" "$E"
