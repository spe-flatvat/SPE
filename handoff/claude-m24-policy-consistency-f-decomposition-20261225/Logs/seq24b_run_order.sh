#!/bin/bash
cd /home/claude/m22w
while pgrep -f seq24.sh >/dev/null; do sleep 5; done
export SPE_SS_INSTITUTION=S1 SPE_ROW_CAPACITY=ON SPE_HH_ASSET=ON SPE_COMMON_FINANCIAL_MARKET=ON SPE_AC_ROUTE=C_NEGATIVE_M05
SPE_M23_F_START=APR SPE_AC_GROWTH=0.0 bash runcase.sh M24FA0
SPE_M23_F_START=APR SPE_AC_GROWTH=-0.005 bash runcase.sh M24FAM
echo SEQ24B done >> times.txt
