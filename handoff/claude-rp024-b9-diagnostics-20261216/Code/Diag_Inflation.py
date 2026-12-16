"""Diagnostic: sensitivity of B9 results (family C) to the constant base inflation in the legacy price path (1.02 per year -> 1+pi).
Runner code unchanged except one constant in the staged legacy risk-price line (see Diag_Run.py). Usage: python3 -I Diag_Inflation.py RAW_B9 RAW_000 RAW_010 RAW_020 RAW_030 OUT_CSV
RAW_B9 = original-settings re-run output (raw/C). The 2% control must equal it exactly."""
import sys, pandas as pd, numpy as np
labs = {"B9原本設定(再実行)": sys.argv[1], "0%": sys.argv[2], "1%": sys.argv[3], "2%(対照)": sys.argv[4], "3%": sys.argv[5]}
K = ["condition","path","risk_case","policy","year"]
D = {l: pd.read_csv(f"{p}/Annual_BASE.csv") for l, p in labs.items()}
ctrl = D["2%(対照)"].set_index(K).real_gdp_trn.sub(D["B9原本設定(再実行)"].set_index(K).real_gdp_trn).abs().max()
print("control (2% patched vs original) max |real GDP diff| =", ctrl)
rows = []
for l, A in D.items():
    bg = A[A.risk_case=="BACKGROUND"].set_index(["condition","path","policy","year"])
    for (c,p,pol), g in A[A.risk_case=="BACKGROUND"].groupby(["condition","path","policy"]):
        g = g.sort_values("year"); rows.append(dict(setting=l,condition=c,path=p,policy=pol,risk_case="BACKGROUND",
            real2055=g.real_gdp_trn.iloc[-1], nominal2055=g.nominal_gdp_trn.iloc[-1], deflator_ratio_2055=g.implicit_gdp_deflator.iloc[-1]/g.implicit_gdp_deflator.iloc[0],
            central_debt2055=g.central_debt.iloc[-1], uncovered2055=g.central_uncovered_need.iloc[-1], cum_real_gdp_30y=g.real_gdp_trn.sum(), crisis_vs_own=np.nan, converged_all=(bool(g.converged.all()) if "converged" in g else (bool((g.recovery_converged).all()) if "recovery_converged" in g else None))))
    for (c,p,r,pol), g in A[A.risk_case=="COMPOUND"].groupby(["condition","path","risk_case","policy"]):
        g = g.sort_values("year"); own = [bg.loc[(c,p,pol,y),"real_gdp_trn"] for y in g.year]
        rows.append(dict(setting=l,condition=c,path=p,policy=pol,risk_case=r,real2055=g.real_gdp_trn.iloc[-1], nominal2055=g.nominal_gdp_trn.iloc[-1],
            deflator_ratio_2055=g.implicit_gdp_deflator.iloc[-1]/g.implicit_gdp_deflator.iloc[0], central_debt2055=g.central_debt.iloc[-1], uncovered2055=g.central_uncovered_need.iloc[-1],
            cum_real_gdp_30y=g.real_gdp_trn.sum(), crisis_vs_own=(g.real_gdp_trn.values-own).sum(), converged_all=(bool(g.converged.all()) if "converged" in g else (bool((g.recovery_converged).all()) if "recovery_converged" in g else None))))
pd.DataFrame(rows).round(3).to_csv(sys.argv[6], index=False)
