"""Compare independent cash-availability controls and the pinned native run."""
from pathlib import Path
import sys
import pandas as pd

main, hh, nfc, prior, out = map(Path, sys.argv[1:])
cols = ["year","real_gdp","gdp_nominal","gg_pb","HH_disposable","HH_cash_resource",
        "HH_consumption","I_firm","capital_close","capacity","HH_room","F_room"]
def load(root):
    return pd.read_csv(root/"Kernel_ON_Annual.csv")[cols]
control=load(main)
p=load(prior)
control.merge(p,on="year",suffixes=("_closure","_prior")).to_csv(out/"Prior_Comparison.csv",index=False)
rows=[]
for name,path in (("HH",hh),("NFC",nfc)):
    t=load(path)
    r=control.merge(t,on="year",suffixes=("_control","_shock"))
    for col in cols[1:]:
        r[col+"_effect"]=r[col+"_shock"]-r[col+"_control"]
    rows.append(r.assign(target=name))
    print(name,r[["year","real_gdp_effect","HH_consumption_effect","I_firm_effect","capacity_effect"]].to_string(index=False))
x=pd.concat(rows,ignore_index=True)
assert x.loc[(x.target=="HH") & x.year.eq(2027),"HH_consumption_effect"].iloc[0]<0
assert x.loc[(x.target=="NFC") & x.year.eq(2027),"I_firm_effect"].iloc[0]<0
assert x.loc[(x.target=="NFC") & x.year.eq(2028),"capacity_effect"].iloc[0]<0
x.to_csv(out/"Independent_Cash_Transmission.csv",index=False)
