"""M24o tables.  analyze.py RUNS   (from the delivery root).  Missing values stay empty.  Python -I -B."""
import sys
import pandas as pd
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import Y, rd, cases
R = sys.argv[1]; new, old, ALL = cases()
TAX = ("consumption_tax", "corporate_tax", "income_tax", "other_production_tax", "import_consumption_tax")
GOVS = ("GOV", "SS_PEN", "SS_MED", "SS_LTC", "SS_OTH")
def s(d, col): return d.groupby("year")[col].sum().reindex(Y).fillna(0.0)
annual, funds, cb, contribution = [], [], [], []
for c, v in ALL.items():
    k = rd(R, c, "Kernel_ON_Annual").set_index("year").reindex(Y); cr = rd(R, c, "Credit_Annual").set_index("year").reindex(Y)
    L = rd(R, c, "ledger"); L = L[L.year >= 2027]; u = rd(R, c, "unpaid_lines"); u = u[u.year >= 2027]
    g = rd(R, c, "Government_Market").set_index("year").reindex(Y); vm = rd(R, c, "Volume_Measure_Annual").set_index("year").reindex(Y)
    rs = rd(R, c, "Bank_Reserve_Entries"); boj = rd(R, c, "BOJ_Annual").set_index("year").reindex(Y); fm = rd(R, c, "Financial_Movements")
    sb = rd(R, c, "Sector_Book")
    base = dict(case=c, policy=v["policy"], year=Y)
    def book(sec, ins, side="asset"):
        x = sb[(sb.sector == sec) & (sb.instrument == ins)].set_index("year")[side]
        return x.reindex(Y).fillna(0.0)
    opt = lambda n: cr[n].fillna(0.0) if n in cr else pd.Series(0.0, index=Y)
    tax = L[L.payee.isin(GOVS) & L["item"].isin(TAX)]
    def fin_net(d):
        d = d[(d.payer == "FIN") ^ (d.payee == "FIN")]; return s(d.assign(x=d.paid.where(d.payer == "FIN", -d.paid)), "x")
    onus = fin_net(L); old_claims = fin_net(rd(R, c, "repayments").query("year >= 2027"))   # late payments of earlier claims (e.g. delayed bank dividends)
    rsv = lambda f: s(rs[f(rs)], "signed_proxy_flow")
    m = cr.liq_min_parameter; signed_close = cr.reserves_close - cr.proxy_encumbered - m * cr.deposits_close
    annual.append(pd.DataFrame(dict(**base, gdp_nominal=k.gdp_nominal, real_gdp=vm.real_gdp_constant_price,
        household_consumption=k.HH_consumption, household_disposable_income=k.HH_disposable, business_investment=k.I_firm,
        housing_investment=k.HH_housing_inv, government_consumption=k.G_cash + k.G_noncash_cfc, government_investment=k.I_gg,
        government_bond_offer=g.offer, government_bond_bought_by_bank=g.fin_actual, government_bond_unraised=g.unraised,
        government_bond_above_issue_frame=g.above_frame, government_bond_unabsorbed_by_buyers=g.unabsorbed,
        bank_dividends_declared=cr.dividends_declared, bank_dividends_paid=cr.dividends_paid,
        unpaid_government_and_funds=s(u[u.payer.isin(GOVS)], "unpaid"), unpaid_all_payers=s(u, "unpaid"), tax_cash_current=s(tax, "paid"),
        firm_credit_requested=cr.demand_nfc, firm_credit_approved=cr.approved_nfc, firm_credit_executed=cr.executed_nfc,
        firm_loans_close=cr.loans_nfc_close, bank_deposits_close=cr.deposits_close, reserve_proxy_close=cr.reserves_close,
        liquidity_headroom_close=signed_close, capital_ratio=cr.capital_ratio, bank_equity_close=cr.equity_close,
        central_bank_loan_close=opt("cb_loan_close"), central_bank_bond_purchases=opt("cb_bought"),
        central_bank_interest_paid_by_bank=opt("cb_interest"), treasury_receipt_from_central_bank=boj.treasury_posted), index=Y))
    ins_engine = (cr.consolidated_fin_bonds - cr.bonds_close); d_ins = ins_engine.diff().fillna(ins_engine.iloc[0])
    dD = cr.deposits_close - cr.deposits_open
    legacy = cr.legacy_loan_net_hh + cr.legacy_loan_net_nfc
    ops = rsv(lambda r: r.evidence == "DIAGNOSTIC_CENTRAL_BANK_OPERATION")
    custody = rsv(lambda r: (r.phase == "RECLASSIFICATION") & (r.counterparty == "BOJ") & (r.evidence != "DIAGNOSTIC_CENTRAL_BANK_OPERATION"))
    funds.append(pd.DataFrame(dict(**base, reserve_open=cr.reserves_open_proxy, central_bank_operations_net=ops,
        flow_with_depositors=rsv(lambda r: r.phase.isin(["CURRENT", "PRIOR"])), custody_deduction=custody,
        other_reclassification=rsv(lambda r: (r.phase == "RECLASSIFICATION") & (r.counterparty != "BOJ")),
        leak_assumption=-cr.reserve_leak_memo, reserve_close=cr.reserves_close,
        reserve_unexplained=cr.reserves_close - cr.reserves_open_proxy - cr.bank_cash_flow + cr.reserve_leak_memo,
        deposit_open=cr.deposits_open, new_loans=cr.executed_total, loan_principal_repaid=-cr.principal_repaid, legacy_loan_change=legacy,
        bank_government_bond_purchase=cr.bond_net, insurer_bond_purchase=d_ins, bank_net_payments_to_depositors=onus, bank_payments_of_earlier_claims=old_claims,
        treasury_receipt_from_central_bank=boj.treasury_posted,
        deposit_unexplained=dD - cr.executed_total + cr.principal_repaid - legacy - cr.bond_net - d_ins - onus - old_claims - boj.treasury_posted,
        deposit_close=cr.deposits_close, required_liquidity=m * cr.deposits_close, liquidity_headroom_close=signed_close,
        lending_capacity_liquidity=cr.cap_liquidity, lending_capacity_capital=cr.cap_capital, binding=cr.binding,
        borrower_limit_firm=cr.cap_borrower_nfc if "cap_borrower_nfc" in cr else None, firm_loan_demand=cr.demand_nfc,
        government_bond_offer=g.offer, government_bond_bought=g.fin_actual, government_bond_unraised=g.unraised), index=Y))
    text = lambda n: cr[n] if n in cr else pd.Series("NONE", index=Y)
    cb.append(pd.DataFrame(dict(**base, instrument=text("cb_kind"), supply_reason=text("cb_reason"), shortage=opt("cb_need"),
        eligible_demand=opt("cb_eligible_demand"), loan_open=opt("cb_loan_open"), loan_repaid=opt("cb_repaid"), loan_drawn=opt("cb_draw"),
        loan_close=opt("cb_loan_close"), interest_paid_by_bank=opt("cb_interest"), collateral_capacity=opt("cb_collateral_capacity"),
        bonds_bought=opt("cb_bought"),
        boj_bonds=book("BOJ", "BOND"), boj_loans=book("BOJ", "BOJLOAN"), boj_reserves_liability=book("BOJ", "RESERVES", "liability"),
        boj_coupon_custody=book("BOJ", "COUPON_CUSTODY"), boj_equity=book("BOJ", "EQ", "liability"),
        boj_reserve_interest_unpaid=book("BOJ", "INT_PAYABLE", "liability"), bank_bonds=book("BANK", "BOND"),
        bank_reserves_book=book("BANK", "RESERVES"), bank_loan_from_boj=book("BANK", "BOJLOAN", "liability"),
        bank_coupon_custody=book("BANK", "COUPON_CUSTODY", "liability"), government_bonds_outstanding=book("GOV", "BOND", "liability"),
        boj_coupon_accrued=boj.coupon_accrued, boj_reserve_interest_accrued=boj.interest_accrued, boj_pretax=boj.pretax,
        boj_tax_paid=boj.tax_paid, boj_remittance_paid=boj.remit_paid, treasury_receipt=boj.treasury_receipt), index=Y))
A = pd.concat(annual); B = pd.concat(funds); C = pd.concat(cb)
for name, t in (("Comparison_Annual", A), ("Bank_Funds_Tracking", B), ("Central_Bank_Annual", C)):
    t.to_csv(f"Data/{name}_M24o.csv", index=False, float_format="%.10g"); print(name, len(t))
STOCK = {"firm_loans_close", "bank_deposits_close", "reserve_proxy_close", "liquidity_headroom_close", "capital_ratio", "bank_equity_close", "central_bank_loan_close"}
metrics = [x for x in A.columns if x not in ("case", "policy", "year")]
a = A.set_index(["case", "year"])
val = lambda c, n: a.loc[c][n].loc[2055] if n in STOCK else a.loc[c][n].sum(min_count=1)
pd.DataFrame([dict(case=c, policy=ALL[c]["policy"], label=ALL[c]["label"], metric=n, aggregation="value_2055" if n in STOCK else "sum_2027_2055",
    value=val(c, n), status="DIAGNOSTIC_NOT_ADOPTED") for c in ALL for n in metrics]).to_csv("Data/Comparison_Cumulative_M24o.csv", index=False, float_format="%.8g")
PAIRS = [("custody_correction_SQ", "PBXQ", "MNRQ"), ("custody_correction_F", "PBXF", "MNRF"), ("custody_correction_N3", "PBXN", "MNRN"),
    ("F_minus_SQ_corrected", "PBXF", "PBXQ"), ("N3_minus_SQ_corrected", "PBXN", "PBXQ"), ("loan_candidate_no_stress_SQ", "PIYQ", "PBXQ")]
for t, p in (("Q", "SQ"), ("F", "F"), ("N", "N3")):
    PAIRS += [(f"stress_effect_{p}", "PSX" + t, "PBX" + t), (f"boj_loan_{p}", "PFY" + t, "PSX" + t), (f"boj_purchase_{p}", "PPX" + t, "PSX" + t),
              (f"purchase_minus_loan_{p}", "PPX" + t, "PFY" + t)]
for k_, x_ in (("stress", "PSX"), ("loan", "PFY"), ("purchase", "PPX")):
    PAIRS += [(f"F_minus_SQ_{k_}", x_ + "F", x_ + "Q"), (f"N3_minus_SQ_{k_}", x_ + "N", x_ + "Q")]
GDP = ("owner_service", "HH_market_consumption", "C_npish", "HH_housing_inv", "I_firm", "I_gg", "I_npish", "G_cash", "G_noncash_cfc", "X", "M", "cash_delivery_unpaid_domestic_orders")
def parts(c):
    k = rd(R, c, "Kernel_ON_Annual").set_index("year").reindex(Y)
    z = {n: (k[n].fillna(0.0) if n in k else pd.Series(0.0, index=Y)) for n in GDP}
    z["M"] = -z["M"]; z["cash_delivery_unpaid_domestic_orders"] = -z["cash_delivery_unpaid_domestic_orders"]
    return pd.DataFrame(z), k.gdp_nominal
diff = []
for name, x, y in PAIRS:
    d = a.loc[x][metrics] - a.loc[y][metrics]
    q = d.reset_index(); q.insert(0, "comparison", name); diff.append(q)
    (px, gx), (py, gy) = parts(x), parts(y); dp = px - py; dg = gx - gy
    for part in GDP:
        contribution += [dict(comparison=name, year=t, component=part, contribution=dp[part].loc[t]) for t in Y]
        contribution.append(dict(comparison=name, year="2027-2055", component=part, contribution=dp[part].sum()))
    contribution.append(dict(comparison=name, year="2027-2055", component="gdp_nominal_total", contribution=dg.sum()))
    contribution.append(dict(comparison=name, year="2027-2055", component="residual", contribution=(dg - dp.sum(axis=1)).sum()))
pd.concat(diff).to_csv("Data/Difference_Annual_M24o.csv", index=False, float_format="%.8g")
pd.DataFrame(contribution).to_csv("Data/GDP_Contribution_M24o.csv", index=False, float_format="%.8g")
# Which limit is at work, by case (years counted over 2027-2055).
rows = []
for c, v in ALL.items():
    t = A[A.case == c].set_index("year"); b = B[B.case == c].set_index("year"); z = C[C.case == c].set_index("year")
    rows.append(dict(case=c, policy=v["policy"],
        years_bond_above_issue_frame=int((t.government_bond_above_issue_frame > 1e-8).sum()), bond_above_issue_frame=t.government_bond_above_issue_frame.sum(),
        years_bond_unabsorbed=int((t.government_bond_unabsorbed_by_buyers > 1e-8).sum()), bond_unabsorbed=t.government_bond_unabsorbed_by_buyers.sum(),
        years_reserve_headroom_zero_or_less=int((b.liquidity_headroom_close <= 1e-6).sum()), years_reserve_headroom_negative=int((b.liquidity_headroom_close < -1e-6).sum()),
        years_collateral_limit=int((z.supply_reason == "COLLATERAL_LIMIT").sum()), years_purchase_cap=int((z.supply_reason == "ANNUAL_CAP").sum()),
        years_capital_capacity_below_liquidity_and_demand=int(((b.lending_capacity_capital < b.firm_loan_demand) & (b.firm_loan_demand > 0)).sum()),
        years_no_firm_loan_request=int((t.firm_credit_requested <= 1e-8).sum()), years_firm_approved_below_request=int((t.firm_credit_requested - t.firm_credit_approved > 1e-8).sum()),
        firm_requested=t.firm_credit_requested.sum(), firm_approved=t.firm_credit_approved.sum(), firm_executed=t.firm_credit_executed.sum()))
pd.DataFrame(rows).to_csv("Data/Constraint_Classification_M24o.csv", index=False, float_format="%.8g")
# Entries of the central-bank operations, rebuilt from the run outputs (the same amounts NativeCBOps.close and NativeCB post).
J = []
def add(c, y, op, amount, lines):
    if abs(amount) > 1e-12: J.extend(dict(case=c, year=y, operation=op, sector=s_, instrument=i, side=d, delta=sign * amount) for s_, i, d, sign in lines)
for c, v in ALL.items():
    z = C[C.case == c].set_index("year")
    for y in Y:
        add(c, y, "loan_change", z.loan_drawn[y] - z.loan_repaid[y], [("BANK", "RESERVES", "A", 1), ("BANK", "BOJLOAN", "L", 1), ("BOJ", "BOJLOAN", "A", 1), ("BOJ", "RESERVES", "L", 1)])
        add(c, y, "loan_interest", z.interest_paid_by_bank[y], [("BANK", "RESERVES", "A", -1), ("BANK", "EQ", "L", -1), ("BOJ", "RESERVES", "L", -1), ("BOJ", "EQ", "L", 1)])
        add(c, y, "bond_purchase", z.bonds_bought[y], [("BANK", "BOND", "A", -1), ("BANK", "RESERVES", "A", 1), ("BOJ", "BOND", "A", 1), ("BOJ", "RESERVES", "L", 1)])
J = pd.DataFrame(J); J.to_csv("Data/CB_Operations_Journal_M24o.csv", index=False, float_format="%.10g")
g = J.assign(x=J.delta).groupby(["case", "year", "operation", "side"]).x.sum().unstack("side").fillna(0.0)
print("journal", len(J), "max |A-L|", float((g.get("A", 0) - g.get("L", 0)).abs().max()))
