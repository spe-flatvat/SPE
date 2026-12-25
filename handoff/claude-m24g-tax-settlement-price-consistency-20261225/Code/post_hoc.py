"""Post-hoc tables: old M24c/M24e criteria under the price candidate, and the F rebate connection.  post_hoc.py RUNS (from the delivery root)."""
import sys
import pandas as pd
R = sys.argv[1]
def rd(c, f): return pd.read_csv(f"{R}/X_{c}/{f}.csv")
def ct(c): t = rd(c, "Tax_Sources"); t = t[(t.source == "consumption_tax") & (t.year >= 2027)]; return t.groupby("year").accrued.sum()
rows = []
for i, (c, b, oc, ob) in dict(O1=("G24OE0", "G24OG0", "F24E0", "F24G0"), O2=("G24OEM", "G24OI0", "F24EM", "F24I0")).items():
    for rule, x, y in (("現行", oc, ob), ("名目予算固定", c, b)):
        f = rd(x, "F_Base_Annual").set_index("year"); e = ct(x) - ct(y) - f.sq_tax_moved_to_held; over = e > 1e-9
        rows.append(dict(check=i, rule=rule, status="FAIL" if over.any() else "PASS", years=" ".join(str(int(v)) for v in e.index[over]), n_years=int(over.sum()), max_excess=float(e.max())))
def C(c): return rd(c, "Common_Base_Annual").groupby("year").first()
for rule, p in (("現行", "F24"), ("名目予算固定", "G24")):
    X = {k: C(p + k) for k in ("HQ", "HF", "HN", "TQ", "TF", "TN")}; q = lambda k: X[k].adjust_total / X[k].gross; mg, ys = 0.0, []
    for hp, tp in (("HF", "TF"), ("HN", "TN")):
        g = ((q(hp) - q("HQ")) - (q(tp) - q("TQ"))).abs(); mg = max(mg, float(g.max())); ys += [f"{tp[1]}:{v}" for v in g.index[g > 1e-12]]
    rows.append(dict(check="O3", rule=rule, status="PASS" if mg < 1e-12 else "FAIL", years=" ".join(ys), n_years=len(ys), max_excess=mg))
pd.DataFrame(rows).to_csv("Data/Old_Criteria_Under_Candidate_M24g.csv", index=False, float_format="%.6g")
d = []
for c, l in (("F24RB", "現行ルール"), ("G24RB", "名目予算固定")):
    x = rd(c, "F_Rebate_Annual"); x.insert(0, "rule", l); x.insert(0, "case", c); d.append(x)
pd.concat(d).to_csv("Data/F_Rebate_Connection_M24g.csv", index=False, float_format="%.10g")
