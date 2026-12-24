#!/bin/bash
# usage: Run_Case.sh ROOT TAG [ENV=VALUE ...]   (ROOT = M22 root whose stages/bank_cb already carries the overlay)
# Cases of this delivery: CR0 (no flags), CRR (SPE_CR_RISK=ON), CRP (+SPE_CR_PRICE=ON), CR (+SPE_CR_HURDLE=ON), CR2 (repeat of CR).
# Run them one after another: parallel runs share one fiscal-source.git and fail (observed, disclosed in the Report).
set -euo pipefail
root=$(realpath "$1"); tag=$2; shift 2
package="$root/source/handoff/chatgpt-m22-integrated-runtime-20261224"
echo "X_$tag SQ COMMON NONE 1 BOTH 0 0 2055 A" > "$root/case_$tag.txt"
env "$@" bash "$package/Run.sh" "$root" "$root/case_$tag.txt"
