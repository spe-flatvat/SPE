"""Compare complete 2026–2055 M21 runs against the fixed existing-tax control."""
import argparse
from pathlib import Path

import pandas as pd

CASES = ("FUND", "STANDARD", "CAPITAL", "LIQUIDITY")
TOL = 1e-8
YEARS = list(range(2026, 2056))
FLOW = """demand_hh demand_nfc approved_hh approved_nfc rejected executed_hh executed_nfc
principal_repaid new_arrears provision dividends_declared dividends_paid""".split()
MACRO = """real_gdp gdp_nominal HH_consumption HH_housing_inv I_firm capital_close capacity
formation_real nominal_tax gg_pb""".split()


def read(run, name):
    return pd.read_csv(run / (name+".csv")).set_index("year")


def diagnose(run, label, sna):
    annual = read(run, "Kernel_ON_Annual")
    fiscal = read(run, "Kernel_ON_Fiscal").query("scope=='GENERAL_GOVERNMENT'")
    cash = read(run, "Cash_Annual")
    accrual = read(run, "ledger")
    noncash = read(run, "noncash")
    journal = read(run, "accounting_journal").query("sector=='FIN'")
    profit = read(run, "enterprise_profit").query("sector=='FIN'")
    assert annual.index.tolist() == YEARS
    assert cash.index.tolist() == YEARS and fiscal.index.tolist() == YEARS
    assert tuple(annual.loc[2026,["real_gdp","gdp_nominal"]]) == (580.,600.)
    assert cash.bop_ca_financed.abs().max() < TOL
    for df in (accrual,noncash):
        df["external"] = df.item.str.startswith("property_income_external_") & (df.payer.eq("ROW") | df.payee.eq("ROW"))
    def external(df, col):
        selection = df[df.external]
        return selection[col].where(selection.payer.eq("ROW"),-selection[col]).groupby(level=0).sum().reindex(YEARS,fill_value=0.)
    result = annual[MACRO].copy()
    result.loc[2026,["nominal_tax","gg_pb"]] = fiscal.loc[2026,["tax","pb"]].to_numpy()
    result["gni_diagnostic"] = annual.gdp_nominal + external(accrual,"accrued") + external(noncash,"amount")
    result["fiscal_gap"] = fiscal.uncovered_need
    result["payables"] = cash.payables_close
    result["receivables"] = annual.filter(regex=r"^AR_").sum(axis=1)
    result["deflator"] = annual.defl
    assert (result.payables-result.receivables).abs().max() <= TOL
    result["fin_entrepreneurial_profit"] = profit.entrepreneurial_profit
    result["fin_cash_net"] = journal.cash_net+journal.repayment_net
    result["fin_claims_unsettled"] = annual.AR_FIN
    result["fin_payables_unsettled"] = annual.AP_FIN
    # Existing unallocated household property-income envelope is a ceiling.
    # SNA weights label the composition only; the parent is untouched.
    hh_unallocated = accrual.query("payer=='CLR' and payee=='HH' and item=='property_income_received'").accrued.groupby(level=0).sum()
    fin_unallocated = accrual.query("payer=='FIN' and payee=='CLR' and item=='property_income_paid'").accrued.groupby(level=0).sum()
    eligible = fin_unallocated.reindex(YEARS,fill_value=0.)
    weights = sna[["invest_inc_policyholders","invest_inc_pension"]] / sna.prop_paid_total
    envelope = (eligible*weights.sum()).clip(upper=hh_unallocated.reindex(YEARS,fill_value=0.))
    result["hh_insurance_income_diagnostic"] = envelope*weights.iloc[0]/weights.sum()
    result["hh_pension_income_diagnostic"] = envelope*weights.iloc[1]/weights.sum()
    result["hh_unallocated_remainder"] = hh_unallocated.reindex(YEARS,fill_value=0.)-envelope
    if label != "CONTROL":
        credit = read(run, "Credit_Annual")
        assert credit.index.tolist() == YEARS
        assert credit.loc[2027:,"status"].eq("COMMITTED").all()
        x = credit.loc[2027:]
        def check(name, residual):
            m = residual.abs().max()
            assert m <= TOL, (label,name,m)
            return dict(case=label,check=name,max_abs=m,tolerance=TOL)
        movements = read(run,"Financial_Movements")
        hh = movements.query("sector=='HH'").loc[2027:]
        nfc = movements.query("sector=='NFC'").loc[2027:]
        checks = [
            check("borrower HH recorded loan transactions", hh.loan_draw-hh.loan_repay-x.legacy_loan_net_hh-x.executed_hh+x.principal_hh),
            check("borrower NFC recorded loan transactions", nfc.loan_draw-nfc.loan_repay-x.legacy_loan_net_nfc-x.executed_nfc+x.principal_nfc),
            check("transaction kernel reserve-flow basis", x.cash_net_before_reserve_memo-journal.cash_net.loc[2027:]-journal.repayment_net.loc[2027:]),
            check("loans HH carry", x.loans_open_hh.loc[2028:]-x.loans_hh_close.shift().loc[2028:]),
            check("loans NFC carry", x.loans_open_nfc.loc[2028:]-x.loans_nfc_close.shift().loc[2028:]),
            check("deposit carry", x.deposits_open.loc[2028:]-x.deposits_close.shift().loc[2028:]),
            check("bond carry", x.bonds_open.loc[2028:]-x.bonds_close.shift().loc[2028:]),
            check("reserve proxy carry", x.reserves_open_proxy.loc[2028:]-x.reserves_close.shift().loc[2028:]),
            check("equity proxy carry", x.equity_open.loc[2028:]-x.equity_close.shift().loc[2028:]),
            check("screening", x.demand_hh+x.demand_nfc-x.approved_total-x.rejected),
            check("execution <= approval", (x.executed_total-x.approved_total).clip(lower=0)),
            check("deposit creation", x.executed_total-x.deposits_created),
            check("deposit destruction", x.principal_repaid-x.deposits_destroyed),
            check("deposits close", x.deposits_open+x.legacy_deposit_net+x.executed_total-x.principal_repaid-x.deposits_close),
            check("loans HH", x.loans_open_hh+x.legacy_loan_net_hh+x.executed_hh-x.principal_hh-x.loans_hh_close),
            check("loans NFC", x.loans_open_nfc+x.legacy_loan_net_nfc+x.executed_nfc-x.principal_nfc-x.loans_nfc_close),
            check("bond stock", x.bonds_open+x.bond_net-x.bonds_close),
            check("reserve proxy stock", x.reserves_open_proxy+x.cash_net_before_reserve_memo-x.reserve_leak_memo-x.reserves_close),
            check("incremental loan roll", x.incremental_loans_close.diff().fillna(x.incremental_loans_close.iloc[0])-x.executed_total+x.principal_repaid),
            check("past due within principal", (x.arrears_close-x.incremental_loans_close).clip(lower=0)),
            check("dividend limit", (x.dividends_paid-x.dividend_limit).clip(lower=0)),
            check("dividend roll", x.dividends_payable_close.diff().fillna(x.dividends_payable_close.iloc[0])-x.dividends_declared+x.dividends_paid),
            check("dividend bilateral", x.dividends_payable_close-profit.explicit_dividend_close.loc[2027:]),
            check("capital formation", annual.capital_close.loc[2027:]-annual.capital_open.loc[2027:]+annual.depreciation_real.loc[2027:]-annual.formation_real.loc[2027:]),
        ]
        it = read(run,"Iterations").groupby(level=0).tail(1)
        assert it.index.tolist() == YEARS[1:]
        for name in it.filter(regex=r"residual$|^cash_fiscal_delta$"):
            checks.append(check(name,it[name]))
        result = result.join(credit[FLOW+["binding","equity_close","reserves_close","capital_ratio","liquidity_ratio",
                                         "incremental_loans_close","arrears_close","dividends_payable_close"]])
    else:
        checks = []
    return result.assign(case=label), checks


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("runs",type=Path)
    parser.add_argument("sna",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--prefix",default="FIN_FINAL_")
    opts = parser.parse_args()
    names = {"CONTROL":"CONTROL"} | {case:opts.prefix+case for case in CASES}
    sna = pd.read_csv(opts.sna).set_index("item").value_trn
    panels, checks = [], []
    for case, folder in names.items():
        result, tested = diagnose(opts.runs/folder,case,sna)
        panels.append(result)
        checks.extend(tested)
    annual = pd.concat(panels)
    annual.to_csv(opts.output/"Annual.csv")
    compare = ["real_gdp","gdp_nominal","gni_diagnostic","HH_consumption","I_firm","gg_pb","fiscal_gap","payables"]
    base = panels[0][compare]
    delta = pd.concat([frame[compare].subtract(base).assign(case=frame.case) for frame in panels[1:]])
    delta.to_csv(opts.output/"Delta_Control.csv")
    cumulative = annual.loc[annual.index >= 2027].groupby("case")[compare+FLOW].sum(min_count=1)
    cumulative.to_csv(opts.output/"Cumulative_2027_2055.csv")
    pd.DataFrame(checks).to_csv(opts.output/"Integrated_Checks.csv",index=False)


if __name__ == "__main__":
    main()
