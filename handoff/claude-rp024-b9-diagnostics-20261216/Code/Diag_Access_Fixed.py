"""Diagnostic: effect of fixing B8 material access (1.0 or 0.8 for all policies/years) vs B9 as delivered (headroom-dependent). Family C only.
Reads Run.py raw outputs from three settings (unchanged runner code; only Settings.json b8 values differ in the work copies)."""
import sys, pandas as pd
R = {"B9既定(余力依存)": sys.argv[1], "固定1.0": sys.argv[2], "固定0.8": sys.argv[3]}
rows=[]
for lab, d in R.items():
    A = pd.read_csv(f"{d}/Annual_BASE.csv")
    bg = A[A.risk_case=="BACKGROUND"].set_index(["condition","path","policy","year"]).real_gdp_trn
    for (c,p,r,pol),g in A[A.risk_case!="BACKGROUND"].groupby(["condition","path","risk_case","policy"]):
        g=g.sort_values("year"); own=[bg[(c,p,pol,y)] for y in g.year]
        rows.append(dict(setting=lab,condition=c,path=p,risk_case=r,policy=pol,crisis_vs_own_peacetime=(g.real_gdp_trn.values-own).sum(),
            gdp2055=g.real_gdp_trn.iloc[-1], converged_all=bool(g.converged.all()) if "converged" in g else None,
            mean_access=g.material_access.mean() if "material_access" in g else None))
out=pd.DataFrame(rows); out.round(3).to_csv(sys.argv[4],index=False)
