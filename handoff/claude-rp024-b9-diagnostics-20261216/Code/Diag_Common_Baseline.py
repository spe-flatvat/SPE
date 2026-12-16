"""Diagnostic (no model change): re-express B9 crisis results against a COMMON baseline (SQ peacetime, same path) and split into
level gap (policy peacetime - SQ peacetime) and crisis gap (crisis - own peacetime). Usage: python3 -I Diag_Common_Baseline.py B9_DIR OUT_CSV"""
import sys, pandas as pd
B9, OUT = sys.argv[1], sys.argv[2]
A = pd.concat([pd.read_csv(f"{B9}/Annual_B9_{c}_{p}.csv") for c, p in (("C","NEGATIVE_M05"),("C","BASE_1PCT"),("A","NEGATIVE_M05"))])
bg = A[A.risk_case=="BACKGROUND"].set_index(["condition","path","policy","year"]).real_gdp_trn
sq = bg.xs("SQ", level="policy")
rows=[]
for (c,p,r,pol),g in A[A.risk_case!="BACKGROUND"].groupby(["condition","path","risk_case","policy"]):
    g=g.sort_values("year"); own=[bg[(c,p,pol,y)] for y in g.year]; com=[sq[(c,p,y)] for y in g.year]
    x=g.real_gdp_trn.values
    own_gap=(x-own).sum(); level=(pd.Series(own)-pd.Series(com)).sum(); common=(x-com).sum()
    rows.append(dict(condition=c,path=p,risk_case=r,policy=pol,crisis_vs_own_peacetime=own_gap,peacetime_level_vs_SQ=level,crisis_vs_SQ_peacetime=common,
        crisis_vs_own_pct=100*own_gap/sum(own), min_ratio_to_own=float((x/pd.Series(own)).min()), min_ratio_to_SQ=float((x/pd.Series(com)).min())))
pd.DataFrame(rows).round(3).to_csv(OUT,index=False)
