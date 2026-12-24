#!/bin/bash
# usage: Run_Case.sh ROOT TAG POLICY [ENV=VALUE ...]; all cases use SPE_M23_FOOD_VAT=LAW; run strictly one after another.
#   SQB SQ / SQL SQ (references: no flags)     FL F / N3L N3 (references)
#   Verification-only transfer (NOT a policy value; 4 trn pool -> 2 trn/yr GOV->HH from 2036; any policy):
#   FRX F, FRX3 F, SQX SQ, SQX2 SQ, N3X N3  with  SPE_F_REBATE=ON SPE_F_REBATE_BASIS=TEST_POOL SPE_F_REBATE_TEST_POOL=4 SPE_F_REBATE_CASH_GATE=OFF SPE_F_REBATE_TEST_ANY_POLICY=ON
set -euo pipefail
root=$(realpath "$1"); tag=$2; pol=$3; shift 3
package="$root/source/handoff/chatgpt-m22-integrated-runtime-20261224"
echo "X_$tag $pol COMMON NONE 1 BOTH 0 0 2055 A" > "$root/case_$tag.txt"
env SPE_M23_FOOD_VAT=LAW "$@" bash "$package/Run.sh" "$root" "$root/case_$tag.txt"
