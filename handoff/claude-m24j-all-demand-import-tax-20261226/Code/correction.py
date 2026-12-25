"""Old (superseded, uncorrected M) vs corrected (SPE_IMPORT_M_CONSISTENT=ON) results.  correction.py RUNS  (from the delivery root)."""
import csv, sys
import pandas as pd
R = sys.argv[1]
sup = {r["case"]: r for r in csv.DictReader(open("Config/Superseded_Cases.csv", encoding="utf-8"))}
new_id = lambda c: {"I24": "V24", "J24": "K24"}[c[:3]] + c[3:]
def series(c):
    k = pd.read_csv(f"{R}/X_{c}/Kernel_ON_Annual.csv"); k = k[k.year >= 2027].set_index("year")
    a = pd.read_csv(f"{R}/X_{c}/Volume_Measure_Annual.csv").set_index("year").loc[k.index]
    g = pd.read_csv(f"{R}/X_{c}/Tax_Audit_Annual.csv").set_index("year").loc[k.index]
    return pd.DataFrame(dict(gdp_nominal=k.gdp_nominal, imports_M=k.M, real_gdp_constant_price=a.real_gdp_constant_price, consumption_tax_cash=g.cash, gov_debt_gg=k.gg_debt))
S = {c: (series(c), series(new_id(c))) for c in sup}
rows = []
def put(kind, label, old, new, a, b):
    for n in old.columns:
        stock = n == "gov_debt_gg"
        o = old[n].loc[2055] if stock else old[n].sum(); x = new[n].loc[2055] if stock else new[n].sum()
        rows.append(dict(kind=kind, comparison=label, old_case=a, corrected_case=b, metric=n, aggregation="value_2055" if stock else "sum_2027_2055", old=o, corrected=x, corrected_minus_old=x - o, unit="trn yen"))
for c, (o, x) in S.items(): put("level", c, o, x, c, new_id(c))
for c, v in sup.items():
    if v["policy"] == "SQ": continue
    q = c[:-1] + "Q"
    if q in S: put("policy_gap", f"{v['policy']}-SQ {c[:-1]}", S[c][0] - S[q][0], S[c][1] - S[q][1], f"{c} - {q}", f"{new_id(c)} - {new_id(q)}")
pd.DataFrame(rows).to_csv("Data/Correction_Old_vs_Corrected_M24j.csv", index=False, float_format="%.8g")
x = pd.DataFrame(rows); x = x[(x.kind == "policy_gap") & (x.metric == "real_gdp_constant_price")]
for r in x.itertuples(): print(f"{r.comparison:14s} old {r.old:8.1f} corrected {r.corrected:8.1f}")
