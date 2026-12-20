#!/bin/bash
set -euo pipefail
h=$(realpath "$1")
out=$2
local_delivery=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
enterprise="$h/chatgpt-enterprise-profit-native-integration-20261220"
bash "$enterprise/Code/Stage.sh" "$h" "$h/chatgpt-claude-property-income-native-integration-20261220" "$out"
for path in audited financial repayment external_native asset_liq choice; do
  modules=""
  case "$path" in
    audited) prior=enterprise; code="$h/chatgpt-financial-agent-native-integration-20261220/Code"; patches=AgentYear_Trace;;
    financial) prior=audited; code="$h/chatgpt-financial-agent-native-integration-20261220/Integration/Code"; patches="AgentYear CashBridge"; modules="NativeCredit FINDividends fin_credit";;
    repayment) prior=financial; code="$h/chatgpt-credit-repayment-native-fix-20261220/Code"; patches="AgentYear NativeCredit fin_credit"; modules=credit_engine;;
    external_native) prior=repayment; code="$h/chatgpt-external-financial-native-integration-20261220/Code"; patches="AgentYear CashBridge NativeCredit fin_credit"; modules="NativeExternal ext_settle";;
    asset_liq) prior=external_native; code="$h/chatgpt-financial-asset-liquidity-native-integration-20261220/Code"; patches="AgentYear CashBridge NativeExternal"; modules="NativeAsset ext_claims fin_liq";;
    choice) prior=asset_liq; code="$local_delivery/Code"; patches="AgentYear fin_credit NativeCredit NativeAsset NativeExternal"; modules="NativeChoice credit_choice";;
  esac
  cp -R "$out/$prior" "$out/$path"
  for name in $patches; do patch --batch --forward -d "$out/$path" -p0 < "$code/$name.patch"; done
  for name in $modules; do cp "$code/$name.py" "$out/$path/"; done
done
