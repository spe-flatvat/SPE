"""Year-by-year split of the screening balance sheet residual of the consolidated bank (FIN).
residual = loans + securities + reserves + other loans - allowance - deposits - capital - dividends payable.
Every component is read from the run's own output; `unexplained` is what is left (must be ~0)."""
import pandas as pd

Y = list(range(2027, 2056))


def closure(run):
    rd = lambda f: pd.read_csv(f"{run}/{f}.csv", low_memory=False)
    c = rd("Credit_Annual").set_index("year").reindex(Y)
    e = rd("enterprise_profit"); e = e[e.sector == "FIN"].set_index("year").reindex(Y)
    j = rd("accounting_journal"); j = j[j.sector == "FIN"].set_index("year").reindex(Y)
    L = rd("ledger")
    by = lambda d: d.groupby("year").apply(lambda t: (t.accrued - t.paid).sum(), include_groups=False).reindex(Y).fillna(0.0)
    recv = by(L[(L.payee == "FIN") & (L.payer != "FIN")]); payab = by(L[(L.payer == "FIN") & (L.payee != "FIN")])
    boj = rd("BOJ_Annual").set_index("year").reindex(Y).treasury_receipt
    pen = rd("Pension_Draw_Annual").set_index("year").reindex(Y).draw
    ins = rd("Insurance_Annual").set_index("year").reindex(Y).insurer_bond_close
    assets = c.loans_hh_close + c.loans_nfc_close + c.bonds_close + c.reserves_close + c.other_loans
    allow = c.loss_provision_close
    o = pd.DataFrame(index=pd.Index(Y, name="year"))
    o["loans_securities_reserves"] = assets
    o["allowance"] = allow
    o["deposits"] = c.deposits_close
    o["capital"] = c.equity_close
    o["dividends_payable"] = c.dividends_payable_close
    o["residual"] = assets - allow - c.deposits_close - c.equity_close - c.dividends_payable_close
    o["change_residual"] = o.residual.diff()
    # --- components of the change (2028-55)
    o["income_booked_without_cash"] = -recv
    o["unpaid_payables"] = payab
    o["old_claims_settlement"] = j.repayment_net
    o["fixed_capital_not_carried"] = -e.capex
    o["deposit_from_boj_remittance"] = -boj
    o["deposit_from_pension_bond_draw"] = -pen
    o["deposit_from_insurer_bond_purchase"] = -ins.diff()
    o["journal_items_without_claims"] = j.cash_net - j.accrual_net + recv - payab
    o["capital_roll_vs_accrual"] = j.accrual_net + e.capex - c.retention_for_equity - c.dividends_payable_close.diff()
    zero = pd.Series(0.0, index=o.index)
    # the old 5 % reserve outflow without a counterparty (runs with the leak on) and, in the BOJ-facility runs,
    # reserves supplied by central-bank operations with no matching liability in the screening sheet
    o["reserve_outflow_without_counterparty"] = -c.reserve_leak_memo
    o["reserve_supply_from_boj_operations"] = c.bank_cash_flow.fillna(0.0) if "bank_cash_flow" in c else zero
    parts = list(o.columns[o.columns.get_loc("income_booked_without_cash"):])
    o["unexplained"] = o.change_residual - o[parts].sum(axis=1, min_count=len(parts))
    o.loc[2027, parts + ["unexplained"]] = float("nan")
    o["memo_depreciation_inside_capital"] = e.cfc
    o["memo_bank_capital_cap"] = c.cap_capital
    o["memo_bank_liquidity_cap"] = c.cap_liquidity
    o["memo_required_capital"] = 0.0371 * (assets + c.get("book_adjust", 0.0))
    return o
