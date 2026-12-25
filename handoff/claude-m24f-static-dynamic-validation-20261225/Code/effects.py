"""2x2 factorial controls (model runs, sequential switches) and dynamic trace.  effects.py RUNS  (from the delivery root, after annual.py).
effect of switching a channel is causal ONLY inside this model and for the switched channel; the interaction term is never allocated."""
import sys
import pandas as pd
R = sys.argv[1]
A = pd.read_csv("Data/Annual_Comparison_M24f.csv").set_index(["case", "year"])
def aud(c): return pd.read_csv(f"{R}/X_{c}/Tax_Audit_Annual.csv").set_index("year")
def kern(c): return pd.read_csv(f"{R}/X_{c}/Kernel_ON_Annual.csv").set_index("year")
def series(c):
    a, k, q = aud(c), kern(c), A.loc[c]
    y = a.index
    return pd.DataFrame(dict(consumption_tax_accrued=a.accrued, consumption_tax_cash=a.cash, gross_household_market=a.gross, real_household_market=a.gross / (k.defl[y] * a.price_factor), price_factor=a.price_factor, gdp_deflator=k.defl[y],
        gdp_nominal=q.gdp_nominal, gdp_real=q.gdp_real, hh_cash_resource=q.hh_cash_resource, hh_consumption=q.hh_consumption, gov_unfunded_central_local=q.gov_unfunded_central_local, gov_payable_close=q.gov_payable_close, gov_debt_gg=q.gov_debt_gg), index=y)
FLOW = ["consumption_tax_accrued", "consumption_tax_cash", "gross_household_market", "real_household_market", "gdp_nominal", "gdp_real", "hh_cash_resource", "hh_consumption", "gov_unfunded_central_local"]
STOCK = ["gov_payable_close", "gov_debt_gg"]
groups = [("separation_HOLD", p, f"F24B{p_}", f"F24TO{p_}", f"F24PO{p_}", f"F24H{p_}") for p, p_ in (("SQ", "Q"), ("F", "F"), ("N3", "N"))] + \
         [("separation_TRUE", p, f"F24B{p_}", f"F24TT{p_}", f"F24PO{p_}", f"F24T{p_}") for p, p_ in (("SQ", "Q"), ("F", "F"), ("N3", "N"))] + \
         [("broadening", "F", "F24HF", "F24BT", "F24BP", "F24HC"), ("separation_HOLD_M05", "F", "F24MB", "F24MTO", "F24MPO", "F24MH")]
rows = []
for g, p, base, tax, price, both in groups:
    S = {n: series(c) for n, c in (("base", base), ("tax", tax), ("price", price), ("both", both))}
    eff = dict(total=S["both"] - S["base"], tax_only=S["tax"] - S["base"], price_only=S["price"] - S["base"], interaction=S["both"] - S["tax"] - S["price"] + S["base"])
    for n, d in eff.items():
        for m in FLOW + STOCK:
            rows.append([g, p, n, m, "sum_2027_2055" if m in FLOW else "level_2055", d[m].sum() if m in FLOW else d[m].loc[2055]] + [d[m].loc[y] for y in (2030, 2035, 2045, 2055)])
    pd.concat([d.assign(effect=n, group=g, policy=p) for n, d in eff.items()]).reset_index().to_csv(f"Data/Factorial_Annual_{g}_{p}.csv", index=False, float_format="%.10g")
pd.DataFrame(rows, columns="group,policy,effect,metric,cumulative_type,cumulative,y2030,y2035,y2045,y2055".split(",")).to_csv("Data/Factorial_Summary_M24f.csv", index=False, float_format="%.6f")
# dynamic trace of the old Y3b/Y4b pairs: same-year differences of the model's own accepted values
tr = []
for c, b in (("F24E0", "F24G0"), ("F24EM", "F24I0")):
    d = series(c) - series(b); k = kern(c).select_dtypes("number") - kern(b).select_dtypes("number")
    first = next((int(y) for y in d.index if abs(d.gross_household_market[y]) > 1e-6 or abs(d.consumption_tax_accrued[y]) > 1e-6), None)
    for y in d.index: tr.append(dict(case=c, baseline=b, year=int(y), first_divergence_year=first, **{m: d[m][y] for m in FLOW + STOCK + ["price_factor", "gdp_deflator"]}))
    top = k.loc[first].abs().sort_values(ascending=False).head(25)
    pd.DataFrame(dict(variable=top.index, difference=k.loc[first, top.index].values)).to_csv(f"Data/First_Divergence_{c}.csv", index=False, float_format="%.10g")
    print(c, "first divergence", first)
pd.DataFrame(tr).to_csv("Data/Dynamic_Trace_M24c_M24f.csv", index=False, float_format="%.10g")
s = pd.DataFrame(rows, columns="g,p,e,m,t,c,a,b,cc,d".split(","))
print(s.pivot_table(index=["g", "p", "m"], columns="e", values="c").round(2).to_string())
