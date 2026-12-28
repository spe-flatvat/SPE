import sys, pandas as pd, numpy as np
p=pd.concat([pd.read_csv(f) for f in sys.argv[1:]]).drop_duplicates(["case","year"])
rows=[]
for c,g in p.groupby("case"):
    g=g.set_index("year")
    tag,case=c.split("_",1)
    if tag=="B0" and "_P_" not in case: case=case.rsplit("_",1)[0]+"_P_"+case.rsplit("_",1)[1]
    if tag not in ("B0","E1","E2","EH","EC","EHC","EO","EL","EOH","C2"): continue
    d=g.rgdp.pct_change()*100
    rows.append(dict(case=case,v=tag,y55=g.rgdp[2055],worst45=d.loc[2040:].min(),cum=g.rgdp.sum(),gov=g.gov_debt[2055],pay=g.payables[2055],ndep=g.n_deposits[2055],ar=g.arrears_nfc[2055],liq=g.bank_liq[2055]))
r=pd.DataFrame(rows)
order=[v for v in ["B0","C2","EL","EO","EOH","E1","E2","EC","EH","EHC"] if v in set(r.v)]
r["v"]=pd.Categorical(r.v,order,ordered=True)
cases=[f"GM_{c}_P_{p}" for c in ("PZ","CP") for p in ("SQ","F","N3")]
for k in ["y55","worst45","cum","gov","pay","ndep","ar"]:
    print(k); print(r[r.case.isin(cases)].pivot(index="case",columns="v",values=k).round(1).to_string())
