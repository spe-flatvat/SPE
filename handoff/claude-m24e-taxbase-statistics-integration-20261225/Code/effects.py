"""Macro effect table: each M24e case minus its same-condition baseline, and policy gaps before/after separation.  Run from the delivery root."""
import pandas as pd
A = pd.read_csv("Data/Annual_Comparison_M24e.csv").set_index(["case", "year"]); E = pd.read_csv("Data/Common_Base_Tax_Effect_M24e.csv").drop_duplicates("case")
M = ["nominal_tax", "hh_disposable_accrual", "hh_consumption", "gdp_nominal", "gdp_real", "gov_unfunded_central_local", "gov_payable_close", "gov_debt_gg"]; flow = M[:6]; rows = []
def put(kind, name, a, b):
    d = A.loc[a, M] - A.loc[b, M]
    for m in M: rows.append([kind, name, a, b, m] + [d[m].get(y) for y in (2030, 2035, 2045, 2055)] + [d[m].sum() if m in flow else None])
for r in E.itertuples(): put("case_minus_baseline", r.variant, r.case, r.baseline)
for n, q, f, t in (("0%LAW baseline", "W0Q", "W0F", "W0N"), ("0%LAW HOLD", "E24HQ", "E24HF", "E24HN"), ("0%LAW TRUE", "E24TQ", "E24TF", "E24TN"), ("-0.5%LAW baseline", "SQL", "FL", "N3L"), ("-0.5%LAW HOLD", "E24MQ", "E24MF", "E24MN")):
    put("F_minus_SQ", n, f, q); put("N3_minus_SQ", n, t, q)
for n, f, q in (("0%LAW HOLD+EDU,RENT net", "E24HC", "E24HQ"), ("0%LAW HOLD+EDU,RENT gross", "E24HB", "E24HQ"), ("-0.5%LAW HOLD+EDU,RENT net", "E24MC", "E24MQ")): put("F_minus_SQ", n, f, q)
pd.DataFrame(rows, columns="kind,variant,case,reference,metric,y2030,y2035,y2045,y2055,sum_2027_2055".split(",")).to_csv("Data/Macro_Effects_M24e.csv", index=False, float_format="%.6f")
x = pd.DataFrame(rows, columns="k,v,c,r,m,a,b,cc,d,s".split(","))
print(x.assign(z=x.d.where(~x.m.isin(flow), x.s)).pivot_table(index=["k", "v", "c"], columns="m", values="z").round(1).to_string()); print(x[x.m.isin(["gdp_real", "hh_consumption"])].pivot_table(index=["k", "v", "c"], columns="m", values=["cc", "d"]).round(2).to_string())
