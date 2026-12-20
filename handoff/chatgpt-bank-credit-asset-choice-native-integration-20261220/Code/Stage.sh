#!/bin/bash
set -euo pipefail
h=$(realpath "$1")
out=$(realpath -m "$2")
own=$(cd "$(dirname "$0")" && pwd)
pkg() { echo "$h/chatgpt-$1-20261220"; }
bash "$(pkg financial-credit-allocation-native-integration)/Code/Stage.sh" "$h" "$out"
prior=choice
for pair in government-bond-market-native-integration:gov financial-sector-central-bank-native-integration:k insurance-pension-native-integration:pension central-bank-income-remittance-native-integration:cb public-social-security-funds-native-integration:public_ss external-sector-native-integration:row_native cross-agent-discontinuity-diagnostic:discontinuity; do
  label=${pair%:*}; dest=${pair#*:}
  bash "$(pkg "$label")/Code/Stage.sh" "$out/$prior" "$out/$dest"
  prior=$dest
done
cp -R "$out/discontinuity" "$out/bank"
if [[ -f "$own/NativeChoice.patch" ]]; then
 for n in NativeChoice NativeCredit fin_credit; do patch --batch --forward -d "$out/bank" -p0 < "$own/$n.patch"; done
 cp "$own"/{NativeBank,bank_credit}.py "$out/bank/"
fi
