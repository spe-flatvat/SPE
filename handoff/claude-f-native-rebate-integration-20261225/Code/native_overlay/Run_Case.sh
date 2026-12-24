#!/bin/bash
# usage: Run_Case.sh ROOT TAG POLICY [ENV=VALUE ...]   (ROOT = M22 root whose stages/bank_cb carries the cumulative overlay + this overlay; POLICY = SQ|F|N3)
# Cases of this delivery (all with SPE_M23_FOOD_VAT=LAW; run strictly one after another, parallel runs share one fiscal-source.git and fail):
#   FLB  F                                                                    (OFF regression)
#   FRS  F  SPE_F_REBATE=ON SPE_F_REBATE_BASIS=SQ_CONS
#   FRT  F  SPE_F_REBATE=ON SPE_F_REBATE_BASIS=TAX4_REF SPE_F_REBATE_REF_CSV=<SQL run>/Tax_Sources.csv
#   FRT0 F  (as FRT) SPE_F_REBATE_CASH_GATE=OFF                                (verification only)
#   FRX/FRX2 F SPE_F_REBATE=ON SPE_F_REBATE_BASIS=TEST_POOL SPE_F_REBATE_TEST_POOL=4 SPE_F_REBATE_CASH_GATE=OFF   (mechanism verification only)
#   SQRI SQ / N3RI N3  SPE_F_REBATE=ON SPE_F_REBATE_BASIS=SQ_CONS             (inert)
set -euo pipefail
root=$(realpath "$1"); tag=$2; pol=$3; shift 3
package="$root/source/handoff/chatgpt-m22-integrated-runtime-20261224"
echo "X_$tag $pol COMMON NONE 1 BOTH 0 0 2055 A" > "$root/case_$tag.txt"
env SPE_M23_FOOD_VAT=LAW "$@" bash "$package/Run.sh" "$root" "$root/case_$tag.txt"
