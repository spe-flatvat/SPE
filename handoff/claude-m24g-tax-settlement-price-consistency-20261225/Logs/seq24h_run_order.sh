#!/bin/bash
# M24g run order (sequential).  r TAG POLICY GROWTH [ENV...]   (all runs: LAW)
cd /home/claude/m22w
export SPE_SS_INSTITUTION=S1 SPE_ROW_CAPACITY=ON SPE_HH_ASSET=ON SPE_COMMON_FINANCIAL_MARKET=ON SPE_AC_ROUTE=C_NEGATIVE_M05 SPE_M23_FOOD_VAT=LAW
D=/home/claude/spe/handoff/claude-m24e-taxbase-statistics-integration-20261225/Data
C="SPE_COMMON_BASE_CSV=$D/Common_Base_Input_IO2020_M24e.csv SPE_COMMON_BASE_ALLOW_CANDIDATE=ON"
H="$C SPE_COMMON_BASE_MODE=HOLD"; T="$C SPE_COMMON_BASE_MODE=TRUE"; A=SPE_TAX_AUDIT=ON
S="SPE_TAX_SETTLEMENT=ON SPE_PRICE_AUDIT=ON"
P="SPE_HH_PRICE_RULE=NOMINAL_BUDGET SPE_PRICE_AUDIT=ON"
B="SPE_HH_PRICE_RULE=NOMINAL_BUDGET SPE_PRICE_AUDIT=ON SPE_TAX_SETTLEMENT=ON"
W="SPE_F_BROADEN_COMMON=EDU,RENT SPE_F_BROADEN_CREDIT=ON"
r(){ t=$1; p=$2; g=$3; shift 3; echo "X_$t $p COMMON NONE 1 BOTH 0 0 2055 A" > cases/$t.txt; env SPE_AC_GROWTH=$g "$@" bash runcase.sh $t; j=run-x/runs/X_$t/job; [ -f $j/Jobs.json ] && rm -r -- $j; }
r G24RQ SQ 0.0; r G24RF F 0.0; r G24RN N3 0.0
r G24SQ SQ 0.0 $A $S; r G24SF F 0.0 $A $S; r G24SN N3 0.0 $A $S
r G24PQ SQ 0.0 $A $P; r G24PF F 0.0 $A $P; r G24PN N3 0.0 $A $P
r G24BQ SQ 0.0 $A $B; r G24BF F 0.0 $A $B; r G24BN N3 0.0 $A $B
r G24HQ SQ 0.0 $A $B $H; r G24HF F 0.0 $A $B $H; r G24HN N3 0.0 $A $B $H
r G24TQ SQ 0.0 $A $B $T; r G24TF F 0.0 $A $B $T; r G24TN N3 0.0 $A $B $T
r G24HC F 0.0 $A $B $H $W
r G24MB F -0.005 $A $B; r G24MH F -0.005 $A $B $H
r G24HC2 F 0.0 $A $B $H $W
echo SEQ24H done >> times.txt
