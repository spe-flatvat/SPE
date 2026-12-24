#!/bin/bash
set -euo pipefail
package=$(cd "$(dirname "$0")" && pwd)
root=$(realpath -m "$1")
source_url=${SPE_GIT_URL:-https://github.com/spe-flatvat/SPE.git}
mkdir "$root"
git init --bare -q "$root/fiscal-source.git"
repo="$root/fiscal-source.git"
git -C "$repo" fetch --depth=1 --no-tags --stdin "$source_url" < "$package/Pins.txt"
fixed=a04c73f507183dc091c28ef7dfd5ecc1ff6d5de7
m=handoff/chatgpt-common-financial-market-native-20261223
mkdir -p "$root"/{source,workspace,Code,stages,inputs}
git -C "$repo" archive "$fixed" "$m" \
  handoff/chatgpt-fiscal-agent-native-integration-20261220/{Code,Data/Fixed_Deliveries.csv} \
  handoff/chatgpt-corporate-allocation-contract-credit-native-20261223/Code/Run.sh \
  handoff/chatgpt-bank-income-credit-feedback-20261222/Code/Run.sh \
  handoff/chatgpt-bank-central-bank-liquidity-native-integration-20261220/Code/{Cases,Run}.sh \
  handoff/chatgpt-common-investment-price-surplus-native-20261221/Sources/SNA_Investment.csv \
  handoff/chatgpt-common-corporate-tax-f-measures-20261221/Code/Fixed_Tax_Diagnostic.csv \
  handoff/chatgpt-intraperiod-financial-timing-20261222/Inputs/BOJ_Heterogeneity_2026Q1.csv \
  handoff/chatgpt-primary-income-formation-20261220/Data/BOP_Primary_FY.csv \
  handoff/chatgpt-asset-linked-property-income-20261220/Data/External_Yields.csv \
  handoff/chatgpt-central-bank-income-remittance-native-integration-20261220/Data/SNA_FY2024_Corporate.csv \
  | tar -x -C "$root/source"
(cd "$root/source/$m" && sha256sum -c SHA256SUMS.txt)
ln -s source/handoff "$root/handoff"
h="$root/handoff"
d="$h/chatgpt-fiscal-agent-native-integration-20261220"
cp "$h/chatgpt-common-corporate-tax-f-measures-20261221/Code/Fixed_Tax_Diagnostic.csv" "$root/Code/"
cp "$root/source/$m/Code/Native_Launch.sh" "$root/Run.sh"
cp -a "$root/source/$m/Stage/bank_cb" "$root/stages/"
(cd "$root/stages/bank_cb" && sha256sum -c "$root/source/$m/Logs/Stage_SHA256SUMS.txt")
ln -s handoff/chatgpt-central-bank-income-remittance-native-integration-20261220 "$root/cb"
boj=handoff/claude-financial-agent-credit-supply-20261220/Data/BOJ_Heterogeneity_2026Q1.csv
install -D "$h/chatgpt-intraperiod-financial-timing-20261222/Inputs/BOJ_Heterogeneity_2026Q1.csv" "$root/inputs/$boj"
(cd "$root" && sha256sum -c "$package/Overlay_SHA256SUMS.txt")
(cd "$root/workspace" && bash "$d/Code/Prepare.sh" "$d")
