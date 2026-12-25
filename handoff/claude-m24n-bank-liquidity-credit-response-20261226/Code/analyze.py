"""M24n tables.  analyze.py RUNS   (from the delivery root).  Missing values stay empty.  Python -I -B."""
import sys
import pandas as pd
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import Y, rd, cases
R = sys.argv[1]; new, old, ALL = cases()
TAX = ("consumption_tax", "corporate_tax", "income_tax", "other_production_tax", "import_consumption_tax")
SOC = ("employer_contribution", "household_contribution")
GOVS = ("GOV", "SS_PEN", "SS_MED", "SS_LTC", "SS_OTH")
def s(d, col):
    return d.groupby("year")[col].sum().reindex(Y).fillna(0.0)
annual, bank, borrow = [], [], []
for c, v in ALL.items():
    k = rd(R, c, "Kernel_ON_Annual").set_index("year").reindex(Y); cr = rd(R, c, "Credit_Annual").set_index("year").reindex(Y)
    L = rd(R, c, "ledger"); L = L[L.year >= 2027]; u = rd(R, c, "unpaid_lines"); u = u[u.year >= 2027]
    g = rd(R, c, "Government_Market").set_index("year").reindex(Y); fm = rd(R, c, "Financial_Movements")
    p = rd(R, c, "Corporate_Funding_Plan").set_index("year").reindex(Y); row = rd(R, c, "ROW_Capacity").set_index("year").reindex(Y)
    vm = rd(R, c, "Volume_Measure_Annual").set_index("year").reindex(Y); rs = rd(R, c, "Bank_Reserve_Entries")
    z = lambda n: k[n].fillna(0.0) if n in k else pd.Series(0.0, index=Y)
    tax = L[L.payee.isin(GOVS) & L["item"].isin(TAX)]; soc = L[L.payee.isin(GOVS) & L["item"].isin(SOC)]
    m = cr.liq_min_parameter; signed_close = cr.reserves_close - cr.proxy_encumbered - m * cr.deposits_close
    onus = L[(L.payer == "FIN") ^ (L.payee == "FIN")]; onus = s(onus.assign(x=onus.paid.where(onus.payer == "FIN", -onus.paid)), "x")
    rsv = lambda f: s(rs[f(rs)], "signed_proxy_flow")
    base = dict(case=c, policy=v["policy"], year=Y)
    annual.append(pd.DataFrame(dict(**base, gdp_nominal=k.gdp_nominal, real_gdp=vm.real_gdp_constant_price, deflator=k.defl,
        owner_service=k.owner_service, household_market_consumption=k.HH_market_consumption, npish_consumption=k.C_npish, housing_investment=k.HH_housing_inv,
        business_investment=k.I_firm, government_investment=k.I_gg, npish_investment=k.I_npish, government_consumption=k.G_cash + k.G_noncash_cfc, exports=k.X, imports=k.M,
        unpaid_domestic_orders_removed=-z("cash_delivery_unpaid_domestic_orders"), household_disposable_income=k.HH_disposable, household_consumption=k.HH_consumption,
        tax_accrued=s(tax, "accrued"), tax_cash_current=s(tax, "paid"), social_contribution_accrued=s(soc, "accrued"), social_contribution_cash_current=s(soc, "paid"),
        unpaid_all_payers=s(u, "unpaid"), unpaid_government_and_funds=s(u[u.payer.isin(GOVS)], "unpaid"), unpaid_firms=s(u[u.payer == "NFC"], "unpaid"),
        capital_close=k.capital_close, capacity=k.capacity, firm_credit_requested=cr.demand_nfc, firm_credit_approved=cr.approved_nfc, firm_credit_executed=cr.executed_nfc,
        firm_loans_close=cr.loans_nfc_close, household_loans_close=cr.loans_hh_close, bank_deposits_close=cr.deposits_close, reserve_proxy_close=cr.reserves_close,
        liquidity_headroom_close=signed_close, government_bond_offer=g.offer, government_bond_bought_by_bank=g.fin_actual, government_bond_unraised=g.unraised,
        bank_dividends_paid=cr.dividends_paid, row_cash_in=row.incoming_cash, row_cash_out=row.outgoing_cash, row_deposit_close=row.close_actual), index=Y))
    ins = (cr.consolidated_fin_bonds - cr.bonds_close); d_ins = ins.diff().fillna(ins.iloc[0])
    dD = cr.deposits_close - cr.deposits_open
    new_loans = cr.executed_total; repaid = cr.principal_repaid; legacy = cr.legacy_loan_net_hh + cr.legacy_loan_net_nfc
    bank.append(pd.DataFrame(dict(**base, reserve_open=cr.reserves_open_proxy,
        reserve_flow_with_depositors=rsv(lambda r: r.phase.isin(["CURRENT", "PRIOR"])),
        reserve_custody_central_bank=rsv(lambda r: (r.phase == "RECLASSIFICATION") & (r.counterparty == "BOJ")),
        reserve_custody_insurer_and_other=rsv(lambda r: (r.phase == "RECLASSIFICATION") & (r.counterparty != "BOJ")),
        reserve_leak_assumption=-cr.reserve_leak_memo, reserve_close=cr.reserves_close,
        reserve_unexplained=cr.reserves_close - cr.reserves_open_proxy - cr.bank_cash_flow + cr.reserve_leak_memo,
        deposit_open=cr.deposits_open, new_loans=new_loans, loan_principal_repaid=-repaid, legacy_household_loan_change=cr.legacy_loan_net_hh,
        legacy_firm_loan_change=cr.legacy_loan_net_nfc, bank_government_bond_purchase=cr.bond_net, insurer_bond_purchase=d_ins,
        bank_net_payments_to_depositors=onus, deposit_unexplained=dD - new_loans + repaid - legacy - cr.bond_net - d_ins - onus, deposit_close=cr.deposits_close,
        liq_min_ratio=m, required_liquidity=m * cr.deposits_close, encumbered=cr.proxy_encumbered, liquidity_headroom_close=signed_close,
        lending_capacity_liquidity=cr.cap_liquidity, lending_capacity_capital=cr.cap_capital, equity=cr.equity_close, capital_ratio=cr.capital_ratio,
        binding=cr.binding, government_bond_offer=g.offer, government_bond_bought=g.fin_actual, government_bond_unraised=g.unraised,
        direct_loan_interest_received=s(L[L["item"] == "direct_loan_interest"], "paid"), direct_deposit_interest_paid=s(L[L["item"] == "direct_deposit_interest"], "paid"),
        provision=cr.provision, firm_arrears_close=cr.arrears_nfc_close, household_arrears_close=cr.arrears_hh_close,
        dividends_declared=cr.dividends_declared, dividends_paid=cr.dividends_paid, external_claim_stock=cr.external_stock), index=Y))
    for sec in ("HH", "NFC"):
        low = sec.lower(); f = fm[fm.sector == sec].set_index("year").reindex(Y)
        desired = p.maintenance_demand + p.expansion_demand if sec == "NFC" else k.HH_C_desired + k.HH_I_desired
        own = p.investment_self_funds if sec == "NFC" else k.HH_fund - k.HH_room
        borrow.append(pd.DataFrame(dict(**base, sector=sec, desired_spending=desired, own_funds=own,
            unapproved_room_in_rule=p.legacy_room if sec == "NFC" else k.HH_room, planned_borrowing_in_rule=k.F_borrow_plan if sec == "NFC" else k.HH_borrow_plan,
            credit_requested=cr[f"demand_{low}"], credit_approved=cr[f"approved_{low}"], credit_executed=cr[f"executed_{low}"],
            ledger_loan_draw=f.loan_draw, ledger_loan_repayment=f.loan_repay, approved_loan_principal_paid=cr[f"principal_{low}"],
            legacy_loan_change=cr[f"legacy_loan_net_{low}"], loans_close=cr[f"loans_{low}_close"], arrears_close=cr[f"arrears_{low}_close"],
            unapproved_old_route_draw=f.loan_draw - cr[f"executed_{low}"],
            repayment_unexplained=f.loan_repay - cr[f"principal_{low}"] + cr[f"legacy_loan_net_{low}"] - (f.loan_draw - cr[f"executed_{low}"])), index=Y))
A = pd.concat(annual); B = pd.concat(bank); C = pd.concat(borrow)
for name, t in (("Comparison_Annual", A), ("Bank_Funds_Tracking", B), ("Borrowing_Chain", C)):
    t.to_csv(f"Data/{name}_M24n.csv", index=False, float_format="%.10g"); print(name, len(t))
STOCK = {"capital_close", "capacity", "firm_loans_close", "household_loans_close", "bank_deposits_close", "reserve_proxy_close", "liquidity_headroom_close", "row_deposit_close"}
metrics = [x for x in A.columns if x not in ("case", "policy", "year", "deflator")]
a = A.set_index(["case", "year"])
val = lambda c, n: a.loc[c][n].loc[2055] if n in STOCK else a.loc[c][n].sum(min_count=1)
pd.DataFrame([dict(case=c, policy=ALL[c]["policy"], label=ALL[c]["label"], metric=n, aggregation="value_2055" if n in STOCK else "sum_2027_2055", value=val(c, n),
    status="DIAGNOSTIC_NOT_ADOPTED") for c in ALL for n in metrics]).to_csv("Data/Comparison_Cumulative_M24n.csv", index=False, float_format="%.8g")
PAIRS = [("fix_effect_SQ", "MNRQ", "MNLQ"), ("fix_effect_F", "MNRF", "MNLF"), ("fix_effect_N3", "MNRN", "MNLN"),
    ("F_minus_SQ_baseline", "MNLF", "MNLQ"), ("F_minus_SQ_fix", "MNRF", "MNRQ"), ("N3_minus_SQ_baseline", "MNLN", "MNLQ"), ("N3_minus_SQ_fix", "MNRN", "MNRQ"),
    ("unapproved_room_exclusion_without_fix_SQ", "MNLQ", "MLBQ"), ("unapproved_room_exclusion_with_fix_SQ", "MNRQ", "MNCQ")]
GDP = ("owner_service", "household_market_consumption", "npish_consumption", "housing_investment", "business_investment", "government_investment", "npish_investment",
       "government_consumption", "exports", "imports", "unpaid_domestic_orders_removed")
diff, contrib = [], []
for name, x, y in PAIRS:
    d = a.loc[x][metrics] - a.loc[y][metrics]
    q = d.reset_index(); q.insert(0, "comparison", name); diff.append(q)
    for part in GDP:
        sign = -1.0 if part == "imports" else 1.0
        contrib += [dict(comparison=name, year=t, component=part, contribution=sign * d[part].loc[t]) for t in Y]
        contrib.append(dict(comparison=name, year="2027-2055", component=part, contribution=sign * d[part].sum()))
    res = d.gdp_nominal - sum((-1.0 if p_ == "imports" else 1.0) * d[p_] for p_ in GDP)
    contrib.append(dict(comparison=name, year="2027-2055", component="gdp_nominal_total", contribution=d.gdp_nominal.sum()))
    contrib.append(dict(comparison=name, year="2027-2055", component="residual", contribution=res.sum()))
pd.concat(diff).to_csv("Data/Difference_Annual_M24n.csv", index=False, float_format="%.8g")
pd.DataFrame(contrib).to_csv("Data/GDP_Contribution_M24n.csv", index=False, float_format="%.8g")
# Liquidity headroom = reserves - encumbered - ratio * deposits: cumulative change split by ledger item, from the first year's opening.
head = []
for c in ALL:
    t = B[B.case == c].set_index("year"); m = t.liq_min_ratio.iloc[0]
    open_ = t.reserve_open.loc[2027] - m * t.deposit_open.loc[2027]
    for end in (2040, 2042, 2052, 2055):
        w = t.loc[:end]
        parts = dict(reserve_flow_with_depositors=w.reserve_flow_with_depositors.sum(), reserve_custody_central_bank=w.reserve_custody_central_bank.sum(),
            reserve_custody_insurer_and_other=w.reserve_custody_insurer_and_other.sum(), reserve_leak_assumption=w.reserve_leak_assumption.sum(),
            required_new_loans=-m * w.new_loans.sum(), required_loan_repayment=-m * w.loan_principal_repaid.sum(),
            required_legacy_loan_change=-m * (w.legacy_household_loan_change + w.legacy_firm_loan_change).sum(),
            required_bank_government_bond_purchase=-m * w.bank_government_bond_purchase.sum(), required_insurer_bond_purchase=-m * w.insurer_bond_purchase.sum(),
            required_bank_payments_to_depositors=-m * w.bank_net_payments_to_depositors.sum(), required_unexplained=-m * w.deposit_unexplained.sum(),
            encumbered_at_end=-w.encumbered.loc[end])
        close = w.liquidity_headroom_close.loc[end]
        head.append(dict(case=c, through_year=end, component="opening_headroom", value=open_))
        head += [dict(case=c, through_year=end, component=n, value=v_) for n, v_ in parts.items()]
        head.append(dict(case=c, through_year=end, component="closing_headroom", value=close))
        head.append(dict(case=c, through_year=end, component="residual", value=close - open_ - sum(parts.values())))
pd.DataFrame(head).to_csv("Data/Headroom_Decomposition_M24n.csv", index=False, float_format="%.8g")
