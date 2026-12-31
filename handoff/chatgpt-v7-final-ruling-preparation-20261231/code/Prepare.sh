#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 4 ]]; then
  echo "usage: Prepare.sh CANDIDATE NEW_OUTPUT {BASE|LEDGER} {BASE|RECYCLE}" >&2
  exit 2
fi
candidate=$(realpath "$1")
output=$(realpath -m "$2")
case "$3" in BASE|LEDGER) ;; *) exit 2;; esac
case "$4" in BASE|RECYCLE) ;; *) exit 2;; esac
package=$(cd "$(dirname "$0")/.." && pwd)
(cd "$candidate" && sha256sum --quiet -c SHA256SUMS.txt)
mkdir "$output"
cp -a "$candidate/Runtime/bank_cb" "$output/"
if [[ $3 == LEDGER ]]; then
  patch --batch --forward --fuzz=0 -d "$output/bank_cb" -p1 < "$package/code/F_Ledger_Guard.patch"
fi
if [[ $4 == RECYCLE ]]; then
  patch --batch --forward --fuzz=0 -d "$output/bank_cb" -p1 < "$package/code/FX_Recycle.patch"
fi
awk -v f="$3" -v fx="$4" '
  NF {
    if ($0 ~ /SPE_F_REPAY_FUNDABLE=|SPE_RESEARCH_FX_RECYCLE=/) exit 2
    if ($2=="F" && f=="LEDGER") $0=$0 " SPE_F_REPAY_FUNDABLE=LEDGER"
    if (fx=="RECYCLE") $0=$0 " SPE_RESEARCH_FX_RECYCLE=ON"
    print
  }' "$candidate/config/Representative.txt" > "$output/Representative.txt"
test "$(wc -l < "$output/Representative.txt")" -eq 6
printf 'F=%s\nFX=%s\n' "$3" "$4" > "$output/Selections.txt"
(cd "$output/bank_cb" && find . -type f -print0 | sort -z | xargs -0 sha256sum) > "$output/Stage_SHA256SUMS.txt"
