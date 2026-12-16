"""Diagnostic (complement): sensitivity of B9 family-C results to the base inflation constant of the fixed legacy risk-price source.
Substitution method: a git shim returns the pinned compound-risk-addon Run.py with one constant replaced (1.02 -> 1+pi); B9 Run.py/Build.py unchanged.
Usage: python3 -I Diag_Inflation_v2.py RAW_ORIG RAW_000 RAW_010 RAW_020 RAW_030 OUT_DIR"""
import sys, json, pandas as pd, numpy as np
from pathlib import Path
labs = {"原本再実行": sys.argv[1], "0%": sys.argv[2], "1%": sys.argv[3], "2%(対照)": sys.argv[4], "3%": sys.argv[5]}
OUT = Path(sys.argv[6]); OUT.mkdir(parents=True, exist_ok=True)
K = ["condition","path","risk_case","policy","year"]
D = {l: pd.read_csv(f"{p}/Annual_BASE.csv") for l, p in labs.items()}
ctrl = {"max_abs_numeric_cell_diff": float(np.nanmax(np.abs(D["2%(対照)"].select_dtypes("number").values - D["原本再実行"].select_dtypes("number").values)))}
ctrl["keys_equal"] = bool(D["2%(対照)"][K].equals(D["原本再実行"][K]))
print("control 2% vs original:", ctrl)
path_rows = []
for l, A in D.items():
    g = A[(A.condition=="C")&(A.path=="NEGATIVE_M05")&(A.risk_case=="BACKGROUND")&(A.policy=="SQ")].sort_values("year")
    path_rows.append(dict(setting=l, base_deflator_2026=g.b5_b7_base_deflator.iloc[0], base_deflator_2055=g.b5_b7_base_deflator.iloc[-1], base_ratio=g.b5_b7_base_deflator.iloc[-1]/g.b5_b7_base_deflator.iloc[0],
        implied_annual_pct=100*((g.b5_b7_base_deflator.iloc[-1]/g.b5_b7_base_deflator.iloc[0])**(1/29)-1), implicit_deflator_ratio=g.implicit_gdp_deflator.iloc[-1]/g.implicit_gdp_deflator.iloc[0]))
pd.DataFrame(path_rows).round(5).to_csv(OUT/"Base_Price_Path_By_Setting.csv", index=False)
print(pd.DataFrame(path_rows).round(4).to_string())
rows = []
for l, A in D.items():
    A = A.copy(); A["household_real"] = A.household_resource_nominal_trn / A.implicit_gdp_deflator
    A["real_tax"] = A.tax_revenue_trn / A.implicit_gdp_deflator
    bg = A[A.risk_case=="BACKGROUND"].set_index(["condition","path","policy","year"])
    for (c,p,r,pol), g in A.groupby(["condition","path","risk_case","policy"]):
        g = g.sort_values("year")
        d = dict(setting=l, condition=c, path=p, risk_case=r, policy=pol, real2055=g.real_gdp_trn.iloc[-1], nominal2055=g.nominal_gdp_trn.iloc[-1],
            household_real_2055=g.household_real.iloc[-1], household_nominal_2055=g.household_resource_nominal_trn.iloc[-1],
            tax_nominal_2055=g.tax_revenue_trn.iloc[-1], tax_real_2055=g.real_tax.iloc[-1], gg_pb_2055=g.gg_pb.iloc[-1], central_debt_2055=g.central_debt.iloc[-1],
            central_uncovered_2055=g.central_uncovered_need.iloc[-1], debt_to_nominal_gdp_2055=g.central_debt.iloc[-1]/g.nominal_gdp_trn.iloc[-1], cum_central_uncovered=g.central_uncovered_need.sum())
        if r != "BACKGROUND":
            own = bg.loc[(c,p,pol)].loc[g.year.values]
            d["crisis_real_gdp_vs_own"] = float((g.real_gdp_trn.values - own.real_gdp_trn.values).sum())
            d["crisis_household_real_vs_own"] = float((g.household_real.values - own.household_real.values).sum())
            d["crisis_central_uncovered_vs_own_cum"] = float((g.central_uncovered_need.values - own.central_uncovered_need.values).sum())
            d["crisis_gg_pb_vs_own_cum"] = float((g.gg_pb.values - own.gg_pb.values).sum())
            d["crisis_tax_nominal_vs_own_cum"] = float((g.tax_revenue_trn.values - own.tax_revenue_trn.values).sum())
        rows.append(d)
pd.DataFrame(rows).round(3).to_csv(OUT/"Inflation_Sensitivity_v2.csv", index=False)
json.dump(ctrl, open(OUT/"Control_2pct_vs_original.json","w"), indent=1)
