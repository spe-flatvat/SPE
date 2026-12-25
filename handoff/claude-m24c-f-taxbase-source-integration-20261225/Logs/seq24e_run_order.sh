#!/bin/bash
cd /home/claude/m22w
export SPE_SS_INSTITUTION=S1 SPE_ROW_CAPACITY=ON SPE_HH_ASSET=ON SPE_COMMON_FINANCIAL_MARKET=ON SPE_AC_ROUTE=C_NEGATIVE_M05
U=/home/claude/spe/handoff/claude-m24c-f-taxbase-source-integration-20261225/Data/F_Base_Input_EDU_UpperBound_M24c.csv
SPE_AC_GROWTH=-0.005 bash runcase.sh C24R1
SPE_AC_GROWTH=0.0 SPE_F_BASE_CSV=$U SPE_F_BASE_ALLOW_BOUND=ON bash runcase.sh C24S0
SPE_AC_GROWTH=0.0 SPE_F_BASE_CSV=$U SPE_F_BASE_ALLOW_BOUND=ON bash runcase.sh C24E0
SPE_AC_GROWTH=-0.005 SPE_F_BASE_CSV=$U SPE_F_BASE_ALLOW_BOUND=ON bash runcase.sh C24EM
echo SEQ24E done >> times.txt
