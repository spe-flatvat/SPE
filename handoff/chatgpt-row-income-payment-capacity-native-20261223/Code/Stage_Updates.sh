#!/bin/bash
set -euo pipefail
h=$(realpath "$1")
s=$(realpath "$2")
apply() {
    local d="$h/chatgpt-$1/Code"; shift
    echo "$d"
    for f in "$@"; do
        case "$f" in
          *.patch) patch --batch --fuzz=0 -d "$s" -p1 < "$d/$f" ;;
          *) cp "$d/$f" "$s/" ;;
        esac
    done
}
apply integrated-model-critical-fixes-20261220 AgentYear.patch NativeDispatch.patch CashDelivery.py
apply trade-credit-native-policy-comparison-20261220 AgentYear.patch NativeDispatch.patch WedgeSolve.py NativeTrade.py trade_credit.py
apply performance-accrual-policy-comparison-20261220 AgentYear.patch NativeTrade.patch WedgeSolve.patch fulfilment.py
apply common-tax-policy-native-comparison-20261221 AgentYear.patch tax_policy.py
apply f-tax-base-refund-native-integration-20261221 AgentYear.patch FBroadening.py
apply f-broadening-credit-native-20261221 AgentYear.patch f_base.py
apply common-corporate-tax-f-measures-20261221 AgentYear.patch CorporateTax.py corp_f.py
apply common-personal-tax-n3-integration-20261221 AgentYear.patch NativeROW.patch PersonalTax.py n3_tax.py
apply common-transmission-counterfactual-20261221 AgentYear.patch PersonalTax.patch NativeTransmissionDiagnostic.py
apply common-investment-price-surplus-native-20261221 AgentYear.patch NativeInvestmentPrice.py invest_surplus.py
apply government-funds-native-integration-20261221 AgentYear.patch NativeGovernmentFunds.py gov_funds.py
apply opening-bs-unid-native-integration-20261221 AgentYear.patch NativeOpeningAudit.py opening_bs.py
apply anchor-transfer-native-integration-20261221 AgentYear.patch CashBridge.patch NativeAnchorTransfer.py gov_transfer.py
apply government-capital-native-integration-20261221 CashBridge.patch NativeGovernmentCapital.py gov_social.py
apply financial-underwriting-native-integration-20261221 AgentYear.patch NativeUnderwriting.py fin_underwriting.py
apply financial-reproduction-native-integration-20261222 AgentYear.patch NativeBank.patch fin_credit.patch NativeReproduction.py fin_reproduction.py
apply bank-income-credit-feedback-20261222 AgentYear.patch NativeCredit.patch NativeBankIncome.py bank_income.py
apply corporate-debt-investment-native-20261222 AgentYear.patch
apply real-economy-fiscal-evaluation-20261222 R0.patch
apply capital-scope-native-integration-20261222 AgentYear.patch CapitalScope.py
apply native-equilibrium-branch-20261222 AgentYear.patch EquilibriumAudit.py
apply intraperiod-financial-timing-20261222 AgentYear.patch Intraperiod.py timing.py
apply row-settlement-native-20261222 Finance.patch NativeROW.patch Intraperiod.patch RowCashTrace.py
apply external-finance-native-integration-20261223 AgentYear.patch ExternalFinance.py expect.py
apply row-funding-native-continuation-20261223 Native.patch NativeROWFunding.py rowfund.py extacct.py
apply corporate-funding-plan-native-20261223 AgentYear.patch CorporateFunding.py contract.py
apply operating-cash-working-capital-native-20261223 Native.patch StagedNFC.py workingcap.py opcash.py
apply corporate-allocation-contract-credit-native-20261223 AgentYear.patch Intraperiod.patch NativeCredit.patch ContractPriority.py alloc.py
