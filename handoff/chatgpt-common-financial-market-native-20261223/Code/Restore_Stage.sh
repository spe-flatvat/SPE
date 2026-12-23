#!/bin/bash
set -euo pipefail
stage=$(realpath "$1")
handoff=$(realpath "$2")
self=$(dirname "$(realpath "$0")")
for part in operating-cash-working-capital corporate-allocation-contract-credit row-income-payment-capacity social-security-institutional-allocation household-financial-asset-choice; do
    code="$handoff/chatgpt-$part-native-20261223/Code"
    case "$part" in
        operating*) patches=(Native); modules=(StagedNFC workingcap opcash);;
        corporate*) patches=(NativeCredit AgentYear Intraperiod); modules=(alloc ContractPriority);;
        row-*) patches=(AgentYear NativeROW Finance RowCashTrace CashBridge NativeROWFunding); modules=(rowcap NativeROWCapacity);;
        social*) patches=(AgentYear CashBridge); modules=(SSInstitution ssalloc);;
        household*) patches=(AgentYear); modules=(NativeHHAsset hhasset);;
    esac
    for f in "${patches[@]}"; do patch --fuzz=0 -p1 -d "$stage" < "$code/$f.patch"; done
    for f in "${modules[@]}"; do cp "$code/$f.py" "$stage/"; done
done
patch --fuzz=0 -p1 -d "$stage" < "$self/NativeGov.patch"
cp "$self/"{NativeCommonMarket,finmarket}.py "$stage/"
