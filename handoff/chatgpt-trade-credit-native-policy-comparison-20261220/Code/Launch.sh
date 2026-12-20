#!/bin/bash
set -u
d=trade/handoff/chatgpt-bank-central-bank-liquidity-native-integration-20261220
upper=$(cat trade/upper.txt)
for c in "$@"; do
  sol=BRACKET days= through=2055 caseid=C1E1D2
  case "$c" in
     REPRO2) sol= ;;
     D1|D2|D5|D30) days=${c#D}; through=2049 ;;
     MAIN|REPEAT) days=2 ;;
     C2) days=2; caseid=C2E1D2 ;;
  esac
  (
    if [ -n "$days" ]; then export SPE_TRADE_DAYS="$days"; fi
    time SPE_BANK_CB=M1 SPE_S1_CASH_DELIVERY=DIAGNOSTIC SPE_TRADE_SOLVE="$sol" SPE_TRADE_UPPER="$upper" SPE_TRADE_THROUGH="$through" bash "$d/Code/Cases.sh" trade "$caseid" "trade/runs/$c"
  ) >"trade/runs/$c.log" 2>&1 &
done
wait
