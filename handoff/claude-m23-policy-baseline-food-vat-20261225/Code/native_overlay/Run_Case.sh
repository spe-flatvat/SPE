#!/bin/bash
# usage: Run_Case.sh ROOT TAG POLICY [ENV=VALUE ...]   (ROOT = M22 root whose stages/bank_cb carries the cumulative overlay + this overlay; POLICY = SQ|F|N3)
# Cases: M0 SQ; SQL SQ SPE_M23_FOOD_VAT=LAW; SQY SQ SPE_M23_FOOD_VAT=LAW_YEAR; F0 F; FL F LAW; FA F SPE_M23_F_START=APR; FLA F LAW+APR; N30 N3; N3L N3 LAW.
# Run cases one after another (parallel runs share one fiscal-source.git and fail).
set -euo pipefail
root=$(realpath "$1"); tag=$2; pol=$3; shift 3
package="$root/source/handoff/chatgpt-m22-integrated-runtime-20261224"
echo "X_$tag $pol COMMON NONE 1 BOTH 0 0 2055 A" > "$root/case_$tag.txt"
env "$@" bash "$package/Run.sh" "$root" "$root/case_$tag.txt"
