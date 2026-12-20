"""Test committed annual traces at the original tolerances and record gaps."""
import ast
import sys
from pathlib import Path

import pandas as pd


def check(run, output, name):
    checks = []
    def record(test, value, passed):
        checks.append(dict(case=name,test=test,value=value,passed=bool(passed)))

    annual = pd.read_csv(run / "Kernel_ON_Annual.csv").set_index("year")
    record("2026–2055", int(annual.index.max()), list(annual.index)==list(range(2026,2056)))
    record("S4 nominal and real anchor", f"{annual.iloc[0].gdp_nominal}/{annual.iloc[0].real_gdp}",
           (annual.iloc[0].gdp_nominal,annual.iloc[0].real_gdp)==(600.,580.))
    if len(annual) < 2:
        pd.DataFrame(checks).to_csv(output / f"{name}_Checks.csv", index=False)
        return
    r = annual.iloc[1:]
    cap = (r.real_gdp-r.capacity).max()
    record("S1 capacity upper bound", cap, cap<=1e-8)
    formed = (r.capital_open-r.depreciation_real+r.formation_real-r.capital_close).abs().max()
    lag = (r.capital_open-annual.capital_close.shift().loc[r.index]).abs().max()
    record("S1 capital and carry", max(formed,lag), max(formed,lag)<=1e-8)
    cash = pd.read_csv(run / "Cash_Annual.csv").set_index("year")
    journal = pd.read_csv(run / "accounting_journal.csv")
    journal = journal.loc[(journal.year>2026)&(journal.sector!="SS")].copy()
    journal["deposit_delta"] = [cash.at[y,"dep_"+s]-cash.at[y-1,"dep_"+s]
                                for y,s in zip(journal.year,journal.sector)]
    journal["residual"] = journal.deposit_delta-journal.cash_net-journal.repayment_net-journal.financing_net
    error = journal.residual.abs().max()
    record("S2 cash identities", error, error<=1e-6)
    journal.to_csv(output/f"{name}_Cash_Reconciliation.csv",index=False)
    book = pd.read_csv(run / "Sector_Book.csv")
    pair = book.loc[(book.sector=="BOJ")&(book.instrument=="RESERVES")].set_index("year").liability
    credit = pd.read_csv(run / "Credit_Annual.csv").set_index("year")
    reserve = pd.DataFrame(dict(proxy=credit.reserves_close,boj_counterpart=pair)).loc[r.index]
    record("S5 both reserve views present", len(reserve.dropna()), reserve.notna().all().all())
    reserve.to_csv(output/f"{name}_Reserve_Views.csv")
    market = pd.read_csv(run/"Government_Market.csv").set_index("year")
    fiscal = pd.read_csv(run/"Kernel_ON_Fiscal.csv")
    fiscal = fiscal.loc[fiscal.scope=="GENERAL_GOVERNMENT"].set_index("year")
    public = ["GOV","SS_PEN","SS_MED","SS_LTC","SS_OTH"]
    unpaid = pd.read_csv(run/"unpaid_lines.csv")
    repayment = pd.read_csv(run/"repayments.csv")
    funding = pd.DataFrame(dict(accrual_deficit=-fiscal.pb+fiscal.interest_paid-fiscal.interest_received,
        projected_fiscal_funding_gap=fiscal.uncovered_need,
        bond_market_net_need=market.net_need, bond_offer=market.offer, above_frame=market.above_frame,
        issued=market.settled, unraised=market.unraised,
        government_cash_open=market.government_cash_open, government_cash_close=market.government_cash_close,
        new_unpaid=unpaid.loc[unpaid.payer.isin(public)].groupby("year").unpaid.sum().reindex(r.index,fill_value=0),
        old_paid=repayment.loc[repayment.payer.isin(public)].groupby("year").paid.sum().reindex(r.index,fill_value=0),
        payables=(r.AP_GOV+r.AP_SS)))
    attribution = pd.read_csv(run/"Government_Cash_Attribution.csv")
    funding["purchase_cash_gap_attributed_to_unraised_offer"] = funding.index.map(
        attribution.groupby("year").direct_paid_difference.sum()).fillna(0.)
    funding.to_csv(output/f"{name}_Public_Funding.csv")
    ss = pd.read_csv(run/"Public_SS_Annual.csv")
    ss_max = ss.cash_residual.abs().max()
    record("S2 cash identities by SS fund", ss_max, ss_max<=1e-6)
    roll = (funding.payables-(annual.AP_GOV+annual.AP_SS).shift()-funding.new_unpaid+funding.old_paid).abs().max()
    record("S3 public payable roll", roll, roll<=1e-6)
    x = pd.read_csv(run/"Trade_Invoices.csv")
    parts = ["cash","credit","identified_unfulfilled","unidentified_deferral","supply_short"]
    if set(parts)<=set(x.columns):
        gap=(x.order-x[parts].sum(axis=1)).abs().max()
        record("exclusive invoice split", gap, gap<=1e-8 and x.invoice_id.is_unique)
        record("no unidentified credit", len(x.loc[x.terms.eq("UNIDENTIFIED") & x.credit.ne(0.)]),
               x.loc[x.terms.eq("UNIDENTIFIED"),"credit"].eq(0.).all())
        over = r.cash_delivery_unpaid_domestic_cash_over_capacity.max()
        record("executed cash within modeled envelope", over, over<=1e-8)
        domestic = x.loc[x.payee.eq("NFC")].groupby("year")[["order",*parts]].sum()
        residual_output = r.gdp_expenditure_side-domestic.order
        reported_output = residual_output+domestic.cash+domestic.credit+domestic.unidentified_deferral
        err = (reported_output-r.cash_delivery_gdp_expenditure).abs().max()
        record("domestic purchases and residual supply to expenditure", err, err<=1e-8)
        allocated_output = residual_output+domestic.cash+domestic.credit
        over = (allocated_output-r.capacity*r.defl).max()
        record("confirmed allocation within modeled supply", over, over<=1e-8)
    else:
        gap=(x.order-x.cash-x.credit-x.undelivered).abs().max()
        record("fixed C2 invoice split", gap, gap<=1e-8 and x.invoice_id.is_unique)
    roll = pd.read_csv(run/"Trade_Credit_Roll.csv")
    roll_gap = (roll.credit_open+roll.credit_new-roll.old_cash-roll.receivable_close).abs().max()
    record("trade credit roll and counterpart", roll_gap, roll_gap<=1e-8 and
           roll.receivable_close.eq(roll.payable_close).all() and roll.gdp_from_old_cash.eq(0.).all())
    if (run/"Tax_Sources.csv").exists():
        tax = pd.read_csv(run/"Tax_Sources.csv")
        error = (tax.accrued-tax.cash-tax.noncash-tax.unpaid).abs().max()
        record("tax recognition split", error, error<=1e-8)
    trace = pd.read_csv(run/"Iterations.csv")
    if "phase" in trace:
        trace = trace[trace.phase.isna()]
    ends = trace.loc[trace.year.isin(r.index)].groupby("year").tail(1).copy()
    residual = ends.residual_vector.map(lambda values:max(map(abs,ast.literal_eval(values))))
    record("accepted fixed-point residuals", residual.max(), residual.max()<=1e-8)
    record("accepted expenditure residuals", ends.expenditure_residual.abs().max(),
           ends.expenditure_residual.abs().max()<=1e-8)
    ends.to_csv(output/f"{name}_Accepted_Residuals.csv",index=False)
    pd.DataFrame(checks).to_csv(output/f"{name}_Checks.csv",index=False)


if __name__ == "__main__":
    check(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
