#!/bin/bash
set -euo pipefail
P=d-fixed/handoff/claude-post-m24-d-series-symmetry-20261228
AT=d-fixed/handoff/claude-m24at-final-credit-closure-20261227
M=d-fixed/handoff/chatgpt-m22-integrated-runtime-20261224
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 GIT_SSL_CAINFO="$CODEX_PROXY_CERT"
python -c 'import sys,numpy,pandas,scipy;print(sys.version,numpy.__version__,pandas.__version__,scipy.__version__)' > d-stage-b/Environment.txt
awk '$1 ~ /^(OFF_GM_CP_P_SQ|EO_GM_(CP|PZ)_P_(SQ|F|N3)|EL_GM_(CP|PZ)_P_N3|EOH_GM_CP_P_(SQ|F|N3))$/' "$P"/Config/Jobs_Stage*.txt > d-stage-b/Focused_Jobs.txt
test "$(wc -l < d-stage-b/Focused_Jobs.txt)" -eq 12
test "$(cut -d' ' -f1 d-stage-b/Focused_Jobs.txt | sort -u | wc -l)" -eq 12
mv d-calc/stages/bank_cb d-calc/stages/bank_cb_m22
cp -a "$P/Runtime/bank_cb" d-calc/stages/
bash "$AT/Repro_Code/repro.sh" "$M" d-calc d-stage-b/Focused_Jobs.txt "$AT/Config" 6 | tee d-stage-b/Execution.log
