"""M24at vs M24ar (same jobs, only SPE_CREDIT_BASE=PRIOR added).  usage (delivery directory):
python -I -B Code/compare_at.py ../claude-m24ar-final-comparison-20261227
Writes Data/Change_vs_M24ar.csv, Data/Investment_Zero_and_Drop.csv, Data/Funding_Constraints.csv.
A case that stopped in M24ar has no old values (not filled in)."""
import sys
from pathlib import Path
import pandas as pd

OLD = Path(sys.argv[1])
A = pd.read_csv("Data/Annual_Comparison.csv", low_memory=False)
B = pd.read_csv(OLD / "Data/Annual_Comparison.csv", low_memory=False)
A, B = A[A.condition != "M"], B[B.condition != "M"]
FLOW = ["real_gdp", "nominal_gdp", "consumption_volume", "firm_investment_nominal", "credit_new_nfc", "tax_total", "social_contributions"]
STOCK = ["government_debt", "government_unpaid", "social_funds_unpaid", "loans_nfc", "nfc_principal_arrears", "bank_equity"]
rows, drops, cons = [], [], []
old_runs = {r: x.set_index("year") for r, x in B.groupby("run")}
for run, x in A.groupby("run"):
    x = x.set_index("year")
    o = old_runs.get(run)
    if o is not None and o.index.max() < 2055:
        o = None
    meta = dict(run=run, growth=x.growth.iloc[0], scenario=x.scenario.iloc[0], condition=x.condition.iloc[0], policy=x.policy.iloc[0])
    for m in FLOW + STOCK:
        kind = "flow_sum_2027_2055" if m in FLOW else "value_2055"
        new = x[m].sum() if m in FLOW else x[m].loc[2055]
        old = None if o is None else (o[m].sum() if m in FLOW else o[m].loc[2055])
        d = None if o is None else (x[m] - o[m]).abs()
        rows.append(dict(meta, metric=m, kind=kind, m24ar=old, m24at=new, difference=None if old is None else new - old,
                         max_abs_annual_difference=None if d is None else d.max(), year_of_max=None if d is None else int(d.idxmax())))
    r = dict(meta)
    for label, z in (("m24ar", o), ("m24at", x)):
        if z is None:
            r.update({f"{label}_status": "STOP_OR_MISSING"}); continue
        zero = z.index[(z.firm_investment_nominal.abs() < 1e-6) & (z.index >= 2030)]
        yoy = z.real_gdp.pct_change() * 100
        r.update({f"{label}_status": "2055", f"{label}_first_zero_investment_year": int(zero.min()) if len(zero) else "",
                  f"{label}_zero_investment_years": len(zero), f"{label}_largest_real_gdp_fall_pct": yoy.min(),
                  f"{label}_largest_fall_year": int(yoy.idxmin()), f"{label}_real_gdp_2055": z.real_gdp.loc[2055],
                  f"{label}_principal_arrears_first_year": int(z.index[z.nfc_principal_arrears > 1e-6].min()) if (z.nfc_principal_arrears > 1e-6).any() else ""})
    drops.append(r)
pd.DataFrame(rows).to_csv("Data/Change_vs_M24ar.csv", index=False, float_format="%.10g")
pd.DataFrame(drops).to_csv("Data/Investment_Zero_and_Drop.csv", index=False, float_format="%.6g")

# policy correspondence: which years the borrower limit held back firm credit (raw Credit_Annual)
raw = Path("Raw")
for run in sorted(p.name for p in raw.iterdir()):
    f = raw / run / "Credit_Annual.csv"
    if not f.exists():
        continue
    c = pd.read_csv(f)
    c = c[c.year >= 2027]
    lim = c[(c.demand_nfc - c.approved_nfc) > 1e-6]
    zero = c[(c.demand_nfc > 1e-6) & (c.approved_nfc < 1e-6)]
    cons.append(dict(run=run, first_year_credit_cut=int(lim.year.min()) if len(lim) else "", years_credit_cut=len(lim),
                     first_year_no_new_credit_with_demand=int(zero.year.min()) if len(zero) else "", years_no_new_credit_with_demand=len(zero),
                     borrower_cap_min=c.cap_borrower_nfc.min(), capital_cap_min=c.cap_capital.min(), liquidity_cap_min=c.cap_liquidity.min(),
                     screening_base_2027=c.screening_base_nfc.iloc[0], screening_base_2055=c.screening_base_nfc.iloc[-1],
                     unmet_demand_sum=(c.demand_nfc - c.approved_nfc).sum()))
pd.DataFrame(cons).to_csv("Data/Funding_Constraints.csv", index=False, float_format="%.8g")
D = pd.DataFrame(drops)
M = D[D.condition == "P"]
print(M[["run", "m24ar_first_zero_investment_year", "m24at_first_zero_investment_year", "m24ar_largest_real_gdp_fall_pct", "m24ar_largest_fall_year", "m24at_largest_real_gdp_fall_pct", "m24at_largest_fall_year", "m24ar_real_gdp_2055", "m24at_real_gdp_2055"]].to_string(index=False))
C = pd.DataFrame(rows)
C = C[C.condition == "P"]
print(C.assign(a=C.difference.astype(float).abs()).groupby(["policy", "growth", "metric"]).a.max().unstack([0, 1]).to_string())
print("zero investment new, all runs:", [r["run"] for r in drops if r.get("m24at_zero_investment_years", 0)])
