#!/bin/bash
# M24g post-hoc runs: old O1/O2 criteria under the price candidate (F, no LAW).
cd /home/claude/m22w
export SPE_SS_INSTITUTION=S1 SPE_ROW_CAPACITY=ON SPE_HH_ASSET=ON SPE_COMMON_FINANCIAL_MARKET=ON SPE_AC_ROUTE=C_NEGATIVE_M05
D=/home/claude/spe/handoff/claude-m24e-taxbase-statistics-integration-20261225/Data
O="SPE_F_BASE_CSV=$D/F_Base_Input_EDU_UpperBound_M24c.csv SPE_F_BASE_ALLOW_BOUND=ON"
P="SPE_TAX_AUDIT=ON SPE_HH_PRICE_RULE=NOMINAL_BUDGET SPE_PRICE_AUDIT=ON"
r(){ t=$1; g=$2; shift 2; echo "X_$t F COMMON NONE 1 BOTH 0 0 2055 A" > cases/$t.txt; env SPE_AC_GROWTH=$g "$@" bash runcase.sh $t; j=run-x/runs/X_$t/job; [ -f $j/Jobs.json ] && rm -r -- $j; }
r G24OG0 0.0 $P; r G24OE0 0.0 $P $O; r G24OI0 -0.005 $P; r G24OEM -0.005 $P $O
