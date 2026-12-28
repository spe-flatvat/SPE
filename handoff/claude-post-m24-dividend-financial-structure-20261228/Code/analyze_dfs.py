"""Comparison tables of B0 / B3 / C1-C3 and sensitivities.
usage: analyze_dfs.py VIEW WORK_DIR(with extract/*.pkl.gz from checks_cand.py) CASE_VIEW_CSV OUT_DIR
Cumulative values are 2027-2055.  Real = nominal / GDP deflator of the same run; units: trillion yen."""
import sys
from pathlib import Path
import numpy as np, pandas as pd

view, work, plan, out = map(Path, sys.argv[1:])
YRS = pd.Index(range(2027, 2056), name="year")


def read(d, name):
    p = d / (name + ".csv")
    return pd.read_csv(p, low_memory=False) if p.exists() and p.stat().st_size > 2 else None


def yearly(t, name, sector=None):
    if sector is not None:
        t = t[t.sector == sector]
    return t.set_index("year")[name].reindex(YRS)


def load(tag):
    d = view / ("X_" + tag)
    x = pd.read_pickle(work / "extract" / (tag + ".pkl.gz")); a = x["a"]
    v = read(d, "Volume_Measure_Annual").set_index("year").reindex(YRS)
    k = read(d, "Kernel_ON_Annual").set_index("year").reindex(YRS)
    f = read(d, "Kernel_ON_Fiscal"); f = f[f.scope == "GENERAL_GOVERNMENT"].set_index("year").reindex(YRS)
    cr = read(d, "Credit_Annual").set_index("year").reindex(YRS)
    cp = read(d, "Corporate_Funding_Plan").set_index("year").reindex(YRS)
    h = read(d, "HH_Asset_Annual").set_index("year").reindex(YRS)
    ep = read(d, "enterprise_profit")
    fr = read(d, "F_Rebate_Annual").set_index("year").reindex(YRS)
    gd = read(d, "Gov_Delivery_Annual")
    defl = v.gdp_deflator_current
    r = pd.DataFrame(index=YRS)
    r["real_gdp"] = v.real_gdp_constant_price; r["nominal_gdp"] = v.gdp_nominal; r["deflator"] = defl
    r["capacity"] = k.capacity
    r["hh_accrual_disposable_income"] = a.household_accrual_income
    r["hh_accrual_disposable_income_real"] = a.household_accrual_income / defl
    r["hh_cash_receipts"] = h.cash_receipts
    r["hh_cash_receipts_real"] = h.cash_receipts / defl
    r["hh_consumption_real"] = (k.HH_market_consumption + k.owner_service) / defl
    r["firm_investment_real"] = k.I_firm / defl
    r["firm_dividends_declared"] = yearly(ep, "dividend_declared", "NFC")
    r["firm_dividends_paid"] = yearly(ep, "explicit_dividend_paid", "NFC")
    r["firm_retention_accrual"] = yearly(ep, "retention_accrual", "NFC")
    r["firm_deposits"] = yearly(ep, "deposits_close", "NFC")
    r["firm_free_cash_open"] = cp.opening_discretionary
    r["firm_investment_funded"] = cp.investment
    r["firm_credit_request"] = cp.credit_request; r["firm_credit_approval"] = cp.credit_approval
    r["firm_loans"] = cr.loans_nfc_close; r["firm_arrears"] = cr.arrears_nfc_close
    r["firm_current_unpaid"] = a.nfc_current_unpaid
    r["gov_unpaid_stock"] = a.government_unpaid + a.social_funds_unpaid
    r["gov_debt"] = f.debt_close; r["gov_interest"] = f.interest_paid; r["gov_primary_balance"] = f.pb
    r["bank_equity"] = cr.equity_close; r["bank_bonds"] = cr.bonds_close; r["bank_deposits"] = cr.deposits_close
    r["bank_reserves"] = cr.reserves_close; r["bank_dividends_paid"] = cr.dividends_paid
    r["cb_loan"] = (cr.cb_loan_close if "cb_loan_close" in cr else pd.Series(0., index=YRS)).fillna(0.)
    r["cb_interest"] = (cr.cb_interest if "cb_interest" in cr else pd.Series(0., index=YRS)).fillna(0.)
    if gd is None:
        r["gov_not_delivered"] = 0.; r["gov_delivery_ratio"] = 1.
    else:
        g = gd.set_index("year").reindex(YRS)
        r["gov_not_delivered"] = g[["cut_supplies", "cut_capital", "cut_inkind"]].sum(axis=1).fillna(0.)
        r["gov_delivery_ratio"] = g[["gov_delivery_ratio", "ss_delivery_ratio"]].min(axis=1).fillna(1.)
    for c in ("planned_rebate", "planned_repayment", "rebate_booked", "repayment_paid", "deferred_balance"):
        r["f_" + c] = fr[c] if c in fr else 0.
    r["bank_capital_ratio"] = cr.capital_ratio
    r["bank_signed_liquidity"] = cr.signed_liquidity_at_screen
    r["bank_loans_total"] = cr.loans_hh_close + cr.loans_nfc_close
    r["maintenance_demand"] = cp.maintenance_demand
    r["maintenance_unfunded"] = (cp.maintenance_demand - cp.investment_budget).clip(lower=0.)
    r.attrs["y2030_investment"] = r.firm_investment_real.loc[2030]
    return r


def summary(r):
    late = r.loc[2045:2055]
    yoy = (r.real_gdp.pct_change() * 100).loc[2045:2055]
    stop = late.firm_investment_real < .5 * r.firm_investment_real.loc[2030]
    s = {}
    for c in ("real_gdp", "nominal_gdp", "hh_accrual_disposable_income", "hh_accrual_disposable_income_real", "hh_cash_receipts",
              "hh_cash_receipts_real", "hh_consumption_real", "firm_investment_real", "firm_dividends_declared", "firm_dividends_paid",
              "firm_retention_accrual", "gov_interest", "gov_primary_balance", "gov_not_delivered", "cb_interest", "bank_dividends_paid",
              "f_planned_rebate", "f_planned_repayment", "f_rebate_booked", "f_repayment_paid"):
        s["cum_" + c] = r[c].sum()
    for c in ("gov_debt", "gov_unpaid_stock", "firm_deposits", "firm_loans", "firm_arrears", "bank_equity", "cb_loan", "f_deferred_balance", "real_gdp"):
        s[c + "_2055"] = r[c].loc[2055]
    for c in ("bank_bonds", "bank_capital_ratio", "bank_loans_total"):
        s[c + "_2055"] = r[c].loc[2055]
    s["bank_capital_ratio_min"] = r.bank_capital_ratio.min()
    s["dividend_zero_years"] = int((r.firm_dividends_declared < 1e-8).sum())
    s["investment_zero_years"] = int((r.firm_investment_real < 1e-8).sum())
    s["cum_maintenance_unfunded"] = r.maintenance_unfunded.sum()
    s["cb_loan_max"] = r.cb_loan.max(); s["bank_equity_min"] = r.bank_equity.min()
    s["gov_delivery_ratio_min"] = r.gov_delivery_ratio.min()
    s["worst_gdp_growth_2045_55_pct"] = yoy.min(); s["worst_gdp_growth_year"] = int(yoy.idxmin())
    s["investment_below_half_of_2030_years_2045_55"] = int(stop.sum())
    s["first_year_investment_below_half_2045"] = int(stop[stop].index[0]) if stop.any() else ""
    s["gdp_at_capacity_years_2045_55"] = int((late.real_gdp >= late.capacity * (1 - 1e-6)).sum())
    return s


P = pd.read_csv(plan, keep_default_na=False, na_values=[""]).query("status=='AVAILABLE'")
# "NA" (Nankai) is read as a missing value by many tools, so the output tables spell the crisis out
P["crisis"] = P.crisis.map({"PZ": "PEACE", "CP": "COMPOUND", "TW": "TAIWAN", "NA": "NANKAI"})
assert P.crisis.notna().all()
R = {t: load(t) for t in P.tag}
ann = pd.concat([R[m.tag].reset_index().assign(tag=m.tag, arm=m.arm, growth=m.growth, crisis=m.crisis, policy=m.policy) for m in P.itertuples()])
front = ["tag", "arm", "growth", "crisis", "policy", "year"]
ann[front + [c for c in ann.columns if c not in front]].to_csv(out / "Annual_Comparison.csv", index=False, float_format="%.10g")
cum = ann.copy()
FLOW = ["real_gdp", "nominal_gdp", "hh_accrual_disposable_income", "hh_accrual_disposable_income_real", "hh_cash_receipts", "hh_consumption_real",
        "firm_investment_real", "firm_dividends_paid", "gov_interest", "gov_primary_balance", "gov_not_delivered", "f_planned_rebate", "f_planned_repayment"]
cum[FLOW] = cum.groupby("tag")[FLOW].cumsum()
cum[front + FLOW].to_csv(out / "Cumulative_Comparison.csv", index=False, float_format="%.10g")
S = pd.DataFrame([dict(tag=m.tag, arm=m.arm, growth=m.growth, crisis=m.crisis, policy=m.policy, origin=m.origin, **summary(R[m.tag])) for m in P.itertuples()])
S.to_csv(out / "Case_Summary.csv", index=False, float_format="%.10g")

NUM = [c for c in S.columns if c not in ("tag", "arm", "growth", "crisis", "policy", "origin", "first_year_investment_below_half_2045", "worst_gdp_growth_year")]
key = ["growth", "crisis", "policy"]
base = S[S.arm == "B0"].set_index(key)
E = []
for arm, d in S[S.arm != "B0"].groupby("arm", sort=False):
    d = d.set_index(key)
    diff = d[NUM].astype(float) - base.loc[d.index, NUM].astype(float)
    E.append(diff.assign(arm=arm).reset_index())
pd.concat(E)[["arm"] + key + NUM].to_csv(out / "Effects_vs_B0.csv", index=False, float_format="%.10g")

# policy gaps within the same candidate and scenario
G = []
for (arm, g, c), d in S.groupby(["arm", "growth", "crisis"], sort=False):
    d = d.set_index("policy")
    if not {"SQ", "F", "N3"} <= set(d.index):
        continue
    for pol in ("F", "N3"):
        G.append(dict(arm=arm, growth=g, crisis=c, gap=pol + "-SQ", **(d.loc[pol, NUM].astype(float) - d.loc["SQ", NUM].astype(float)).to_dict()))
G = pd.DataFrame(G)
G.to_csv(out / "Policy_Gaps.csv", index=False, float_format="%.10g")

# step decomposition (same case; differences, not causal proofs)
STEPS = [("dividend_rule (C1-B0)", "C1", "B0"), ("liquidity_basis (C2-B0)", "C2", "B0"), ("liquidity_on_top_of_dividend (C3-C1)", "C3", "C1"),
         ("dividend_on_top_of_liquidity (C3-C2)", "C3", "C2"), ("government_relief (C3-C3P)", "C3", "C3P"),
         ("government_relief_no_dividend_change (C2-C2P)", "C2", "C2P"), ("C3_vs_B3", "C3", "B3")]
COLS = ["cum_real_gdp", "real_gdp_2055", "cum_hh_accrual_disposable_income", "cum_hh_cash_receipts", "cum_hh_consumption_real",
        "cum_firm_investment_real", "cum_firm_dividends_paid", "firm_deposits_2055", "firm_loans_2055", "firm_arrears_2055",
        "gov_debt_2055", "gov_unpaid_stock_2055", "cum_gov_interest", "bank_bonds_2055", "bank_capital_ratio_2055"]
idx = S.set_index(["arm"] + key)
D = []
for label, a_, b_ in STEPS:
    if b_ not in set(S.arm):
        continue
    for gk in idx.loc[b_].index:
        if (a_,) + gk in idx.index:
            D.append(dict(step=label, growth=gk[0], crisis=gk[1], policy=gk[2], **{c: float(idx.loc[(a_,) + gk, c] - idx.loc[(b_,) + gk, c]) for c in COLS}))
pd.DataFrame(D).to_csv(out / "Causal_Decomposition.csv", index=False, float_format="%.10g")

# first year of events (order of occurrence)
T = []
for m in P.itertuples():
    r = R[m.tag]
    cr = read(view / ("X_" + m.tag), "Credit_Annual").set_index("year").reindex(YRS)
    cut = r.firm_credit_request - r.firm_credit_approval
    yoy = r.real_gdp.pct_change() * 100
    events = dict(firm_dividend_zero=r.firm_dividends_declared < 1e-8, maintenance_unfunded_over_1=r.maintenance_unfunded > 1,
                  bank_capital_ratio_below_0045=r.bank_capital_ratio < .045,
                  government_unpaid_over_10=r.gov_unpaid_stock > 10, government_delivery_below_1=r.gov_delivery_ratio < 1 - 1e-9,
                  central_bank_loan_drawn=r.cb_loan > 1e-6, firm_free_cash_below_1=r.firm_free_cash_open < 1,
                  firm_credit_cut_by_borrower_limit=(cut > 5) & (cr.cap_borrower_nfc <= r.firm_credit_approval + 1e-6),
                  firm_credit_cut_by_bank_liquidity=(cut > 5) & (cr.cap_liquidity <= r.firm_credit_approval + 1e-6),
                  firm_arrears_over_1=r.firm_arrears > 1,
                  firm_investment_below_half_of_2030=r.firm_investment_real < .5 * r.firm_investment_real.loc[2030],
                  real_gdp_yoy_le_minus2_from_2045=(yoy <= -2) & (yoy.index >= 2045))
    for name, mask in events.items():
        hit = mask[mask.fillna(False)]
        T.append(dict(tag=m.tag, arm=m.arm, growth=m.growth, crisis=m.crisis, policy=m.policy, event=name,
                      first_year=int(hit.index[0]) if len(hit) else "", years=int(len(hit))))
pd.DataFrame(T).to_csv(out / "Causal_Trace.csv", index=False)
print("runs", len(S), "annual rows", len(ann))
