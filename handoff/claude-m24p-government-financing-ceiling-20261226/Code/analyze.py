"""M24p tables.  analyze.py RUNS   (from the delivery root).  Missing values stay empty.  Python -I -B."""
import csv, sys
import pandas as pd
R = sys.argv[1]; Y = list(range(2027, 2056))
CASES = list(csv.DictReader(open("Config/Cases.csv", encoding="utf-8")))
TAX = ("consumption_tax", "corporate_tax", "income_tax", "other_production_tax", "import_consumption_tax")
SS = ("SS_PEN", "SS_MED", "SS_LTC", "SS_OTH"); GOVS = ("GOV",) + SS
def rd(c, f): return pd.read_csv(f"{R}/X_{c}/{f}.csv", low_memory=False)
def s(d, col="x"): return d.groupby("year")[col].sum().reindex(Y).fillna(0.0)
annual, ledger, decomp = [], [], []
for v in CASES:
    c, p = v["case"], v["policy"]
    if v["profile"] == "REGRESSION": continue
    k = rd(c, "Kernel_ON_Annual").set_index("year").reindex(Y); vm = rd(c, "Volume_Measure_Annual").set_index("year").reindex(Y)
    m = rd(c, "Government_Market").set_index("year").reindex(Y)
    g = rd(c, "Native_Government_Scopes"); cen = g[g.scope == "CENTRAL"].set_index("year").reindex(Y)
    loc = g[g.scope == "LOCAL"].set_index("year").reindex(Y)
    n = rd(c, "Native_Government_Cash"); pool = n[n.account == "GOV_CENTRAL_LOCAL_POOL"].set_index("year"); ssf = n[n.account == "SOCIAL_SECURITY"].set_index("year")
    L = rd(c, "ledger"); L = L[L.year >= 2027]; L = L.assign(unpaid=L.accrued - L.paid)
    rp = rd(c, "repayments"); rp = rp[rp.year >= 2027]
    opt = lambda nm, d: m[nm] if nm in m else d
    arre_need = opt("arrears_need", pd.Series(0.0, index=Y)).fillna(0.0); arre_fin = opt("arrears_financing", pd.Series(0.0, index=Y)).fillna(0.0)
    above_cur = opt("accrual_above_frame", m.above_frame).fillna(m.above_frame)
    tax = L[L.payee.isin(GOVS) & L["item"].isin(TAX)]; oldtax = rp[rp.payee.isin(GOVS) & rp["item"].isin(TAX)]
    T = L[(L.payer == "GOV") & (L["item"] == "gov_to_ss_transfer")]
    base = dict(case=c, policy=p, variant=v["variant"], year=Y)
    annual.append(pd.DataFrame(dict(**base, nominal_gdp=k.gdp_nominal, real_gdp=vm.real_gdp_constant_price,
        household_consumption=k.HH_consumption, household_disposable_income=k.HH_disposable, business_investment=k.I_firm,
        tax_accrued=s(tax, "accrued"), tax_cash_current=s(tax, "paid"), tax_cash_old=s(oldtax, "paid"),
        government_unpaid_new=s(L[L.payer == "GOV"], "unpaid"), social_funds_unpaid_new=s(L[L.payer.isin(SS)], "unpaid"),
        government_payables_close=pool.payables_close.reindex(Y), social_funds_payables_close=ssf.payables_close.reindex(Y),
        social_funds_deposits_close=ssf.deposits_close.reindex(Y), bond_unraised_current=above_cur + m.unabsorbed, bond_above_frame_current=above_cur,
        arrears_requested_not_financed=(m.above_frame - above_cur),
        bond_unabsorbed_by_buyers=m.unabsorbed, central_debt_close=cen.debt_close, central_interest_paid=cen.interest_paid), index=Y))
    ledger.append(pd.DataFrame(dict(**base, frame_cap=m.frame, frame_share_of_nominal_gdp=m.frame / k.gdp_nominal,
        need_current_accrual=m.net_need - arre_need, need_prior_arrears=arre_need, offer_within_frame=m.offer, above_frame_total=m.above_frame,
        settled_to_buyers=m.offer - m.unabsorbed, bought_bank=m.fin_actual, bought_household=m.hh_actual, bought_firm=m.nfc_actual,
        bought_insurer=m.ins_actual, unabsorbed=m.unabsorbed, new_financing_bonds=cen.net_issuance, of_which_arrears_finance=arre_fin,
        refunding_bonds_modelled=float("nan"), redemption=cen.net_redemption, interest_paid=cen.interest_paid,
        net_issuance=cen.net_issuance - cen.net_redemption, debt_open=cen.debt_open, debt_close=cen.debt_close,
        social_fund_supplement_from_government_accrued=s(T, "accrued"), social_fund_supplement_from_government_paid=s(T, "paid"),
        social_fund_borrowing=0.0, social_fund_asset_drawdown=g[g.scope == "SOCIAL_SECURITY"].set_index("year").asset_drawdown.reindex(Y)), index=Y))
    # Why central+local government payables change (cash view).  Positive = raises unpaid.
    due = s(L[L.payer == "GOV"], "accrued"); paid = s(L[L.payer == "GOV"], "paid")
    rev_a = s(L[L.payee == "GOV"], "accrued"); rev_p = s(L[L.payee == "GOV"], "paid")
    old_in = s(rp[rp.payee == "GOV"], "paid"); old_out = s(rp[rp.payer == "GOV"], "paid")
    draw = (pool.account_open - pool.deposits_close).reindex(Y); remit = (pool.financing_net.reindex(Y) - cen.net_issuance)
    fin_cur = cen.net_issuance - arre_fin
    local = (due - rev_a) - (m.net_need - arre_need)
    other_fin = (m.net_need - arre_need) - above_cur - m.unabsorbed - fin_cur
    parts = dict(frame_excess_current=above_cur, buyer_shortfall=m.unabsorbed, local_and_scope_difference=local, other_financing_difference=other_fin,
                 central_bank_receipt_outside_ledger=-remit, uncollected_current_receipts=rev_a - rev_p, old_receipts_collected=-old_in, deposit_drawdown=-draw, arrears_financed=-arre_fin)
    pay = pool.payables_close; d = pd.DataFrame(dict(**base, **parts), index=Y)
    d["sum_of_parts"] = sum(parts.values()); d["payables_change"] = (pay - pool.payables_open).reindex(Y)
    d["old_claims_paid"] = old_out; d["residual"] = d.payables_change - d.sum_of_parts
    decomp.append(d)
A, B, D = (pd.concat(x) for x in (annual, ledger, decomp))
for name, t in (("Comparison_Annual", A), ("Government_Financing_Ledger", B), ("Government_Unpaid_Decomposition", D)):
    t.to_csv(f"Data/{name}_M24p.csv", index=False, float_format="%.10g"); print(name, len(t))
STOCK = {"arrears_requested_not_financed", "government_payables_close", "social_funds_payables_close", "social_funds_deposits_close", "central_debt_close"}
metrics = [x for x in A.columns if x not in ("case", "policy", "variant", "year")]
a = A.set_index(["case", "year"]); cum = []
for v in CASES:
    c = v["case"]
    if v["profile"] == "REGRESSION": continue
    for nm in metrics:
        cum.append(dict(case=c, policy=v["policy"], variant=v["variant"], metric=nm, aggregation="value_2055" if nm in STOCK else "sum_2027_2055",
                        value=a.loc[c][nm].loc[2055] if nm in STOCK else a.loc[c][nm].sum(min_count=1)))
pd.DataFrame(cum).to_csv("Data/Comparison_Cumulative_M24p.csv", index=False, float_format="%.8g")
CTL = {"SQ": "PBXQ", "F": "PBXF", "N3": "PBXN"}; diff, contrib = [], []
GDP = ("owner_service", "HH_market_consumption", "C_npish", "HH_housing_inv", "I_firm", "I_gg", "I_npish", "G_cash", "G_noncash_cfc", "X", "M", "cash_delivery_unpaid_domestic_orders")
def part(c):
    k = rd(c, "Kernel_ON_Annual").set_index("year").reindex(Y)
    z = pd.DataFrame({x: (k[x].fillna(0.0) if x in k else pd.Series(0.0, index=Y)) for x in GDP})
    z["M"] = -z["M"]; z["cash_delivery_unpaid_domestic_orders"] *= -1
    return z, k.gdp_nominal
for v in CASES:
    if v["profile"] != "NEW": continue
    c, x = v["case"], CTL[v["policy"]]
    q = (a.loc[c][metrics] - a.loc[x][metrics]).reset_index(); q.insert(0, "comparison", f"{c}_minus_{x}"); diff.append(q)
    (pc, gc), (px, gx) = part(c), part(x); dp = pc - px; dg = gc - gx
    for nm in GDP:
        contrib += [dict(comparison=f"{c}_minus_{x}", year=t, component=nm, contribution=dp[nm].loc[t]) for t in Y]
        contrib.append(dict(comparison=f"{c}_minus_{x}", year="2027-2055", component=nm, contribution=dp[nm].sum()))
    contrib.append(dict(comparison=f"{c}_minus_{x}", year="2027-2055", component="gdp_nominal_total", contribution=dg.sum()))
    contrib.append(dict(comparison=f"{c}_minus_{x}", year="2027-2055", component="residual", contribution=(dg - dp.sum(axis=1)).sum()))
pd.concat(diff).to_csv("Data/Difference_Annual_M24p.csv", index=False, float_format="%.8g")
pd.DataFrame(contrib).to_csv("Data/GDP_Contribution_M24p.csv", index=False, float_format="%.8g")
