"""Compare the inherited accounting stages before the finance changes."""
from pathlib import Path
import sys
import pandas as pd

before,payroll,prior,out=map(Path,sys.argv[1:])
fixed=pd.read_csv(prior/"Stage_Comparison.csv").query("mode=='payroll'").set_index("year")
p=pd.read_csv(payroll/"Kernel_ON_Annual.csv").set_index("year")
for name in ("real_gdp","gdp_nominal","gg_pb","HH_consumption","HH_disposable","HH_cash_resource","I_firm","I_gg","capital_close"):
    assert (fixed[name].dropna()-p[name].dropna()).abs().max()<1e-8,name
rows=[]
for name,d in (("government_upstream",before),("payroll_only",payroll),("rent_separation",prior)):
    a=pd.read_csv(d/"Kernel_ON_Annual.csv")
    t=pd.read_csv(d/"ledger.csv")
    c=pd.read_csv(d/"Cash_Annual.csv")
    f=pd.read_csv(d/"Kernel_ON_Fiscal.csv").query("scope=='GENERAL_GOVERNMENT'")
    s=a[["year","real_gdp","gdp_nominal","HH_consumption","HH_cash_resource","defl","M"]].copy()
    s["owner_service"]=a.get("owner_service",0)
    s["market_consumption"]=a.get("HH_market_consumption",a.HH_consumption)
    s["owner_income_and_cfc"]=a.get("owner_os",0)+a.get("owner_cfc",0)
    rows.append(s.merge(c[["year","new_unpaid","repaid","payables_close","bop_ca_financed"]],
                        on="year").merge(f[["year","pb","uncovered_need"]],on="year").assign(stage=name))
    u=pd.read_csv(d/"unpaid_lines.csv")
    r=pd.read_csv(d/"repayments.csv")
    rows_by_sector=(u.groupby(["year","payer"]).unpaid.sum().to_frame()
                     .join(r.groupby(["year","payer"]).paid.sum().rename("repaid"),how="outer").fillna(0))
    rows_by_sector.assign(stage=name).to_csv(out/(name+"_arrears_by_debtor.csv"))
q=pd.concat(rows,ignore_index=True)
q.to_csv(out/"Prior_Funding_Channels.csv",index=False)
print(q.groupby("stage")[["uncovered_need","new_unpaid","repaid","bop_ca_financed"]].sum().to_string())
print(q.query("year==2055")[["stage","market_consumption","owner_service","owner_income_and_cfc","HH_cash_resource","M","payables_close"]].to_string(index=False))
