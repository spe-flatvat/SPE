"""Comparison tables of the post-M24 improvement runs.
usage: analyze_new.py M24AT_RAW NEW_RAW OUT_DIR
M24AT_RAW/<case>/ = fixed M24at originals (baseline; the six OFF_* runs reproduce them byte for byte),
NEW_RAW/<arm>_<case>/ = runs of this delivery.  Real values are nominal / gdp_deflator_current."""
import sys
from pathlib import Path
import numpy as np, pandas as pd

BASE, NEW, OUT = map(Path, sys.argv[1:])
GOVS = ["GOV", "SS", "SS_PEN", "SS_MED", "SS_LTC", "SS_OTH"]
PURCH = ["capex_purchase", "gov_supplies_via_producer_aggregate", "ss_inkind_market_purchases",
         "ss_inkind_nonmarket_provision_via_producer_aggregate"]


def read(root, name):
    p = root / (name + ".csv")
    return pd.read_csv(p, low_memory=False) if p.exists() and p.stat().st_size > 2 else None


def load(root):
    v = read(root, "Volume_Measure_Annual").set_index("year")
    y = v.index
    k = read(root, "Kernel_ON_Annual").set_index("year").reindex(y)
    f = read(root, "Kernel_ON_Fiscal")
    f = f[f.scope == "GENERAL_GOVERNMENT"].set_index("year").reindex(y)
    cr = read(root, "Credit_Annual").set_index("year").reindex(y)
    cp = read(root, "Corporate_Funding_Plan").set_index("year").reindex(y)
    h = read(root, "HH_Asset_Annual").set_index("year").reindex(y)
    ep = read(root, "enterprise_profit").query("sector=='NFC'").set_index("year").reindex(y)
    fr = read(root, "F_Rebate_Annual").set_index("year").reindex(y)
    led, un, rep = read(root, "ledger"), read(root, "unpaid_lines"), read(root, "repayments")
    d = pd.DataFrame(index=y)
    defl = v.gdp_deflator_current
    d["real_gdp"] = v.real_gdp_constant_price
    d["nominal_gdp"] = v.gdp_nominal
    d["deflator"] = defl
    d["capacity"] = k.capacity
    d["hh_consumption_real"] = (k.HH_market_consumption + k.owner_service) / defl
    d["firm_investment_real"] = k.I_firm / defl
    d["hh_cash_receipts"] = h.cash_receipts
    d["hh_cash_living"] = h.cash_living
    d["hh_accrual_consumption"] = h.accrual_consumption
    g = led[led.payer.isin(GOVS) & (led.payer != led.payee)]
    d["gov_accrued"] = g.groupby("year").accrued.sum().reindex(y, fill_value=0.)
    d["gov_paid_current"] = g.groupby("year").paid.sum().reindex(y, fill_value=0.)
    d["gov_delivered_purchases"] = g[g["item"].isin(PURCH)].groupby("year").accrued.sum().reindex(y, fill_value=0.)
    new_unpaid = un[un.payer.isin(GOVS)].groupby("year").unpaid.sum().reindex(y, fill_value=0.)
    old_paid = rep[rep.payer.isin(GOVS)].groupby("year").paid.sum().reindex(y, fill_value=0.)
    d["gov_unpaid_new"] = new_unpaid
    d["gov_arrears_repaid"] = old_paid
    d["gov_arrears_stock"] = (new_unpaid - old_paid).cumsum()
    gd = read(root, "Gov_Delivery_Annual")
    if gd is None:
        d["gov_not_delivered"], d["gov_delivery_ratio"] = 0., 1.
    else:
        gd = gd.set_index("year").reindex(y)
        d["gov_not_delivered"] = gd[["cut_supplies", "cut_capital", "cut_inkind"]].sum(axis=1, min_count=1).fillna(0.)
        d["gov_delivery_ratio"] = gd.gov_delivery_ratio.fillna(1.)
    d["gov_debt"] = f.debt_close
    d["gov_interest"] = f.interest_paid
    d["gov_primary_balance"] = f.pb
    d["gov_balance"] = f.balance
    d["firm_free_cash_open"] = cp.opening_discretionary
    d["firm_investment_funded"] = cp.investment
    d["firm_maintenance_demand"] = cp.maintenance_demand
    d["firm_credit_request"] = cp.credit_request
    d["firm_credit_approval"] = cp.credit_approval
    d["firm_dividends_paid"] = ep.explicit_dividend_paid
    d["firm_deposits"] = ep.deposits_close
    d["firm_loans"] = cr.loans_nfc_close
    d["firm_arrears"] = cr.arrears_nfc_close
    d["bank_reserves"] = cr.reserves_close
    d["bank_deposits"] = cr.deposits_close
    d["bank_equity"] = cr.equity_close
    d["bank_dividends_paid"] = cr.dividends_paid
    d["cb_loan"] = cr.cb_loan_close if "cb_loan_close" in cr else 0.
    for col in ("planned_rebate", "planned_repayment", "rebate_booked", "repayment_paid", "deferred_balance"):
        d["f_" + col] = fr[col] if col in fr else 0.      # SQ / N3: the F allocation is inert and has no such columns
    return d


def yoy_min(s, start=None):
    y = s.pct_change() * 100
    if start:
        y = y.loc[start:]
    return float(y.min()), int(y.idxmin())


def summary(d):
    w_all, wy_all = yoy_min(d.real_gdp.loc[2027:])
    w, wy = yoy_min(d.real_gdp, 2045)
    inv = d.firm_investment_real.loc[2027:]
    low = inv[inv < .5 * inv.loc[2030]]
    s = dict(last_year=int(d.index.max()), real_gdp_cum=d.real_gdp.sum(), real_gdp_2050=d.real_gdp[2050], real_gdp_2055=d.real_gdp[2055],
             worst_yoy_pct=w_all, worst_yoy_year=wy_all, worst_yoy_2045_55_pct=w, worst_yoy_2045_55_year=wy,
             years_yoy_le_minus2_2045_55=int((d.real_gdp.pct_change().loc[2045:] <= -.02).sum()),
             firm_investment_real_2030=inv[2030], firm_investment_real_2055=inv[2055], firm_investment_real_min=inv.min(),
             firm_investment_half_of_2030_first=int(low.index[0]) if len(low) else "",
             firm_investment_cum=inv.sum(),
             hh_cash_receipts_cum=d.hh_cash_receipts.sum(), hh_consumption_real_cum=d.hh_consumption_real.sum(),
             hh_consumption_real_2055=d.hh_consumption_real[2055],
             gov_paid_current_cum=d.gov_paid_current.sum(), gov_unpaid_new_cum=d.gov_unpaid_new.sum(),
             gov_arrears_stock_2055=d.gov_arrears_stock[2055], gov_delivered_purchases_cum=d.gov_delivered_purchases.sum(),
             gov_not_delivered_cum=d.gov_not_delivered.sum(), gov_delivery_ratio_min=d.gov_delivery_ratio.min(),
             gov_debt_2055=d.gov_debt[2055], gov_interest_cum=d.gov_interest.sum(), gov_primary_balance_cum=d.gov_primary_balance.sum(),
             firm_dividends_cum=d.firm_dividends_paid.sum(), firm_deposits_2055=d.firm_deposits[2055],
             firm_loans_2055=d.firm_loans[2055], firm_arrears_2055=d.firm_arrears[2055],
             bank_equity_min=d.bank_equity.loc[2027:].min(), bank_equity_2055=d.bank_equity[2055],
             bank_reserves_2055=d.bank_reserves[2055], bank_deposits_2055=d.bank_deposits[2055],
             cb_loan_max=d.cb_loan.fillna(0).max(), cb_loan_2055=float(np.nan_to_num(d.cb_loan[2055])),
             f_planned_rebate_cum=d.f_planned_rebate.sum(), f_rebate_booked_cum=d.f_rebate_booked.sum(),
             f_planned_repayment_cum=d.f_planned_repayment.sum(), f_repayment_paid_cum=d.f_repayment_paid.sum(),
             f_deferred_balance_2055=d.f_deferred_balance[2055])
    return s


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    data = {}
    for p in sorted(NEW.iterdir()):
        if (p / "Volume_Measure_Annual.csv").exists():
            data[tuple(p.name.split("_", 1))] = load(p)
    for case in sorted({c for _, c in data}):
        data[("BASE", case)] = load(BASE / case)
    annual = pd.concat([d.reset_index().assign(arm=a, case=c) for (a, c), d in data.items()], ignore_index=True)
    annual = annual[["arm", "case"] + [x for x in annual.columns if x not in ("arm", "case")]]
    annual.to_csv(OUT / "Annual_Comparison.csv", index=False, float_format="%.10g")
    S = {key: summary(d) for key, d in data.items()}
    T = pd.DataFrame([dict(arm=a, case=c, **s) for (a, c), s in S.items()])
    T.to_csv(OUT / "Case_Summary.csv", index=False, float_format="%.10g")
    keys = [x for x in next(iter(S.values())) if not x.endswith(("_year", "_first", "last_year"))]
    eff = []
    for (a, c), s in S.items():
        if a == "BASE":
            continue
        b = S[("BASE", c)]
        eff.append(dict(arm=a, case=c, **{k: s[k] - b[k] for k in keys}))
    pd.DataFrame(eff).to_csv(OUT / "Effects_vs_Baseline.csv", index=False, float_format="%.10g")
    inter = []
    for c in sorted({c for a, c in data if a == "A12"}):
        need = ["BASE", "A1", "A2", "A3", "A12", "A13", "A23", "INT"]
        if not all((a, c) in S for a in need):
            continue
        for k in keys:
            x = {a: S[(a, c)][k] for a in need}
            o = x["BASE"]
            inter.append(dict(case=c, measure=k, A1=x["A1"] - o, A2=x["A2"] - o, A3=x["A3"] - o,
                              A1xA2=x["A12"] - x["A1"] - x["A2"] + o, A1xA3=x["A13"] - x["A1"] - x["A3"] + o,
                              A2xA3=x["A23"] - x["A2"] - x["A3"] + o,
                              A1xA2xA3=x["INT"] - x["A12"] - x["A13"] - x["A23"] + x["A1"] + x["A2"] + x["A3"] - o,
                              INT=x["INT"] - o))
    pd.DataFrame(inter).to_csv(OUT / "Factorial_Interactions.csv", index=False, float_format="%.10g")
    gaps = []
    for (a, c), s in S.items():
        g, sc, cond, pol = c.split("_")
        sq = (a, f"{g}_{sc}_{cond}_SQ")
        if pol == "SQ" or sq not in S:
            continue
        gaps.append(dict(arm=a, growth=g, crisis=sc, policy=pol,
                         **{k + "_minus_SQ": s[k] - S[sq][k] for k in
                            ("real_gdp_cum", "real_gdp_2055", "hh_consumption_real_cum", "hh_cash_receipts_cum",
                             "firm_investment_cum", "gov_debt_2055", "gov_primary_balance_cum", "gov_arrears_stock_2055",
                             "bank_equity_2055")}))
    pd.DataFrame(gaps).to_csv(OUT / "Policy_Gaps.csv", index=False, float_format="%.10g")
    print(len(data), "series;", len(inter), "interaction rows")


main()
