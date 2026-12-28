#!/usr/bin/env bash
set -euo pipefail
package=$(cd "$(dirname "$0")" && pwd)
usage() { echo "usage: bash run.sh {setup|main|sensitivity} NEW_RUNTIME_DIR [LANES]"; }
if [[ ${1:-} == --help ]]; then usage; exit 0; fi
if [[ $# -lt 2 || $# -gt 3 ]]; then usage >&2; exit 2; fi
mode=$1
case "$mode" in
    setup) ;;
    main) jobs=Main.txt; count=24 ;;
    sensitivity) jobs=Sensitivity.txt; count=6 ;;
    *) usage >&2; exit 2 ;;
esac
root=$(realpath -m "$2")
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python - "$package/requirements.txt" <<'PY'
import importlib.metadata
import platform
import sys
from pathlib import Path

assert platform.python_version() == "3.12.16", platform.python_version()
for line in Path(sys.argv[1]).read_text().splitlines():
    name, expected = line.split("==")
    actual = importlib.metadata.version(name)
    assert actual == expected, f"{name}: expected {expected}, got {actual}"
PY
bash "$package/M22/Setup.sh" "$root"
mv "$root/stages/bank_cb" "$root/stages/bank_cb_m22"
cp -a "$package/Runtime/bank_cb" "$root/stages/bank_cb"
patch --batch --forward -d "$root/stages/bank_cb" -p1 < "$package/Retained_Collateral.patch"
[[ -f "$root/stages/bank_cb/NativeCredit.py" ]]
if [[ $mode == setup ]]; then exit 0; fi
bash "$package/Run_Cases.sh" "$package/M22" "$root" "$package/Config/$jobs" "$package/Inputs" "${3:-2}" | tee "$root/Batch.log"
awk -v expected="$count" 'NF {n++; if ($2 != "exit=0") bad++} END {exit(n != expected || bad != 0)}' "$root/Batch.log"
