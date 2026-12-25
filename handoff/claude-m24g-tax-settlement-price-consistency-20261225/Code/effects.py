"""Control comparisons, interaction with the common separation / broadening, and the volume re-measurement of the M24f factorial.
effects.py RUNS   (from the delivery root, after annual.py)."""
import sys
import pandas as pd
R = sys.argv[1]
A = pd.read_csv("Data/Annual_Comparison_M24g.csv").set_index(["case", "year"])
def rd(c, f): return pd.read_csv(f"{R}/X_{c}/{f}.csv")
def series(c):
    k = rd(c, "Kernel_ON_Annual").set_index("year"); a = rd(c, "Tax_Audit_Annual").set_index("year"); y = a.index; k = k.loc[y]; q = A.loc[c].loc[y]
    cpi = k.defl * a.price_factor
    t = rd(c, "Tax_Sources"); t = t[(t.year >= 2027) & (t.payee == "GOV") & t.source.isin(["consumption_tax", "corporate_tax", "other_production_tax", "income_tax"])].groupby("year")[["accrued", "cash", "unpaid", "old_cash"]].sum()
    cl = rd(c, "Claim_Roll"); gov = cl[(cl.holder == "GOV") & cl["item"].isin(["consumption_tax", "corporate_tax", "other_production_tax", "income_tax"])].groupby("year").close.sum()
    ca = rd(c, "Cash_Annual"); ca = ca[pd.to_numeric(ca.year, errors="coerce").notna()].set_index("year")
    return pd.DataFrame(dict(consumption_tax_accrued=a.accrued, consumption_tax_cash=a.cash, tax_accrued=t.accrued, tax_current_cash=t.cash, tax_prior_recovery=t.old_cash,
        household_market_nominal=a.gross, household_market_volume_cpi=a.gross / cpi, consumer_price_index=cpi, gdp_deflator=k.defl, gdp_nominal=k.gdp_nominal, real_gdp_model=k.real_gdp,
        real_gdp_cpi_volume=(k.gdp_nominal - a.gross * (1 - 1 / a.price_factor)) / k.defl, hh_cash_resource=q.hh_cash_resource, hh_consumption=q.hh_consumption,
        nfc_deposit=q.nfc_deposit, other_claims_repaid=ca.repaid.loc[y], tax_receivable_close=gov.reindex(y).fillna(0.0), gov_unfunded_central_local=q.gov_unfunded_central_local,
        gov_payable_close=q.gov_payable_close, gov_debt_gg=q.gov_debt_gg), index=y)
STOCK = ["tax_receivable_close", "gov_payable_close", "gov_debt_gg", "nfc_deposit"]; LEVEL = ["consumer_price_index", "gdp_deflator"]
def summ(d): return {m: (d[m].loc[2055] if m in STOCK + LEVEL else d[m].sum()) for m in d.columns}
rows, ann = [], []
def put(group, name, d):
    for m, v in summ(d).items(): rows.append([group, name, m, "level_2055" if m in STOCK + LEVEL else "sum_2027_2055", v] + [d[m].loc[y] for y in (2030, 2035, 2045, 2055)])
    ann.append(d.reset_index().assign(group=group, comparison=name))
S = {}
def s(c):
    if c not in S: S[c] = series(c)
    return S[c]
for k, p in (("Q", "SQ"), ("F", "F"), ("N", "N3")):
    base = s("G24S" + k)
    put("four_cells", f"{p}: price only - off", s("G24P" + k) - base); put("four_cells", f"{p}: both - off", s("G24B" + k) - base)
    put("four_cells", f"{p}: recovery only - off", base - s("G24S" + k))   # identical paths by construction (register is observation; see G2)
    put("separation_under_candidate", f"{p} HOLD", s("G24H" + k) - s("G24B" + k)); put("separation_under_candidate", f"{p} TRUE", s("G24T" + k) - s("G24B" + k))
for k, p in (("F", "F"), ("N", "N3")):
    for lab, pre in (("before separation", "G24B"), ("HOLD", "G24H"), ("TRUE", "G24T")):
        put("policy_gap_candidate", f"{p}-SQ {lab}", s(pre + k) - s(pre + "Q"))
put("policy_gap_candidate", "F-SQ HOLD+broadening", s("G24HC") - s("G24HQ"))
for k, p in (("F", "F"), ("N", "N3")): put("policy_gap_current", f"{p}-SQ before separation", s("G24S" + k) - s("G24SQ"))
put("broadening_under_candidate", "F", s("G24HC") - s("G24HF")); put("m05_under_candidate", "F separation HOLD", s("G24MH") - s("G24MB"))
pd.DataFrame(rows, columns="group,comparison,metric,cumulative_type,value,y2030,y2035,y2045,y2055".split(",")).to_csv("Data/Control_Comparison_M24g.csv", index=False, float_format="%.6f")
pd.concat(ann).to_csv("Data/Control_Comparison_Annual_M24g.csv", index=False, float_format="%.10g")
# M24f 2x2 (existing runs, current price rule) measured with the alternative volume deflator
def vol(c):
    k = rd(c, "Kernel_ON_Annual").set_index("year"); a = rd(c, "Tax_Audit_Annual").set_index("year"); k = k.loc[a.index]
    return pd.DataFrame(dict(real_gdp_model=k.real_gdp, real_gdp_cpi_volume=(k.gdp_nominal - a.gross * (1 - 1 / a.price_factor)) / k.defl,
                             gdp_nominal=k.gdp_nominal, household_volume_model=a.gross / k.defl, household_volume_cpi=a.gross / (k.defl * a.price_factor)))
re = []
for g, p, b, t, pr, both in [("separation_HOLD", q, f"F24B{q_}", f"F24TO{q_}", f"F24PO{q_}", f"F24H{q_}") for q, q_ in (("SQ", "Q"), ("F", "F"), ("N3", "N"))] + [("broadening", "F", "F24HF", "F24BT", "F24BP", "F24HC")]:
    X = {n: vol(c).sum() for n, c in (("base", b), ("tax", t), ("price", pr), ("both", both))}
    for m in X["base"].index:
        re.append([g, p, m, X["both"][m] - X["base"][m], X["tax"][m] - X["base"][m], X["price"][m] - X["base"][m], X["both"][m] - X["tax"][m] - X["price"][m] + X["base"][m]])
E = pd.DataFrame(re, columns="group,policy,metric,total,tax_only,price_only,interaction".split(",")); E.to_csv("Data/M24f_Factorial_Volume_Remeasure_M24g.csv", index=False, float_format="%.6f")
print(E.round(1).to_string(index=False))
x = pd.DataFrame(rows, columns="g,c,m,t,v,a,b,cc,d".split(","))
print(x[x.g.isin(["four_cells", "separation_under_candidate", "policy_gap_candidate"])].pivot_table(index=["g", "c"], columns="m", values="v")[["gdp_nominal", "real_gdp_model", "real_gdp_cpi_volume", "household_market_volume_cpi", "consumption_tax_accrued", "consumption_tax_cash", "tax_receivable_close", "gov_debt_gg", "gov_payable_close"]].round(1).to_string())
