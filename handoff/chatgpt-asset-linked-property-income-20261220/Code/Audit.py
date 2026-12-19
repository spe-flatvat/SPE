"""Independent check of stock-to-income, gross accrual, payment and equity."""
from pathlib import Path
import sys

import pandas as pd

full, opening, prior, out=map(Path,sys.argv[1:])
tol=1e-8

def read(root,name):
    return pd.read_csv(root/(name+".csv"))

def near(label,s):
    m=s.abs().max()
    assert pd.notna(m) and m<tol,(label,m)
    print(label,m)

b=read(full,"Balance_Sheets")
basis=read(full,"external_asset_income_basis")
coupon=read(full,"domestic_coupon_basis")
l=read(full,"ledger")
nc=read(full,"noncash")
u=read(full,"unpaid_lines")
repaid=read(full,"repayments")
memo=read(full,"memo_closure_residual")
eq=read(full,"reinvest_equity").set_index("year")
c=read(full,"Cash_Annual").fillna(0.).set_index("year")
j=read(full,"accounting_journal").query("sector=='ROW'").set_index("year")
gov=b.query("sector=='GOV' and instrument=='BOND'").set_index("year")
dep=b.query("sector=='ROW' and instrument=='DEP'").set_index("year")
loans=b.query("instrument=='LOAN'").pivot(index="year",columns="sector",values="close_liability")
banks=b.query("sector=='FIN' and instrument=='LOAN'").set_index("year")
near("domestic loan holder vs issuers",banks.close_asset-loans.sum(axis=1))
deposits=b.query("instrument=='DEP' and sector!='FIN'").groupby("year").close_asset.sum()
near("deposits holder-issuer",deposits-b.query("instrument=='DEP' and sector=='FIN'").set_index("year").close_liability)
allb=b.query("instrument=='BOND'").groupby("year").sum(numeric_only=True)
near("bonds holder-issuer",allb.close_asset-allb.close_liability)
near("coupon source gov debt",coupon.modeled_debt-coupon.year.map(gov.open_liability))
ob=b.query("instrument=='BOND' and sector in ['HH','NFC']").set_index(["year","sector"]).open_asset
keys=pd.MultiIndex.from_frame(coupon[["year","holder"]])
near("coupon observed holder basis",coupon.bond_open-pd.Series(ob.reindex(keys).to_numpy(),index=coupon.index))
dc=l[l.item.eq("gg_interest_direct_holder")].groupby(["year","payee"])[["accrued","paid"]].sum().rename_axis(["year","holder"])
coupon=coupon.set_index(["year","holder"]).join(dc).fillna(0.)
near("coupon actually posted",coupon.matched-coupon.accrued)
assert (coupon.matched<=coupon.target+tol).all()
assert (coupon.paid<=coupon.accrued+tol).all()
coupon["new_unpaid"]=coupon.accrued-coupon.paid
coupon.to_csv(out/"Domestic_Direct_Coupon.csv")
# Reconstruct all cash, noncash, arrears and memo sides for the formed contracts.
tags=basis.assign(item="property_income_external_"+basis.item).set_index(["year","payer","payee","item"])
for t,k,label in ((l,"paid","paid"),(nc,"amount","noncash"),(u,"unpaid","new_unpaid"),
                  (memo,"amount","memo_unpaid"),(repaid,"paid","old_repayment")):
    tags=tags.join(t.groupby(["year","payer","payee","item"])[k].sum().rename(label)).fillna({label:0.})
near("income placement incl noncash",tags.accrual-tags.paid-tags.noncash-tags.new_unpaid-tags.memo_unpaid)
for p,side in (("ROW","assets"),("CLR","liabilities")):
    t=basis[(basis.payer.eq(p))&basis.item.eq("direct_reinvested")].set_index("year")
    near(f"reinvest counterpart {side}",t.accrual-eq["asset_addition" if side=="assets" else "liability_addition"])
    base=t.principal_open.iloc[0]
    near(f"equity opening state {side}",t.principal_open-base-eq[side+"_open"])
    near(f"equity closing rollover {side}",eq[side+"_open"]-eq[side+"_close"].shift(fill_value=0.))
tags.to_csv(out/"External_Asset_Claims_Lifecycle.csv")
eq["settlement_position_close"]=c.get("pay_ROW",0.)-c.get("recv_ROW",0.)-dep.close_asset
eq["settlement_position_open"]=eq.settlement_position_close.shift(fill_value=-dep.open_asset.iloc[0])
eq["recognized_net_flow"]=-j.transformed_net+j.closure_memo_net
eq["combined_position_open"]=eq.settlement_position_open+eq.assets_open-eq.liabilities_open
eq["combined_position_close"]=eq.settlement_position_close+eq.assets_close-eq.liabilities_close
near("combined position vs flows",eq.combined_position_close-eq.combined_position_open-
     eq.recognized_net_flow-eq.asset_addition+eq.liability_addition)
near("no automatic BOP",c.bop_ca_financed)
eq.to_csv(out/"External_Position_Bridge.csv")
rows=[]
for mode,d in (("prior",prior),("opening",opening),("full",full)):
    a=read(d,"Kernel_ON_Annual")
    z=read(d,"Cash_Annual")
    f=read(d,"Kernel_ON_Fiscal").query("scope=='GENERAL_GOVERNMENT'")
    a=a.merge(z[["year","payables_close","repaid","new_unpaid","dep_UNID"]],on="year").merge(f[["year","uncovered_need"]],on="year")
    t=read(d,"ledger")
    n=read(d,"noncash")
    net=pd.Series(0.,index=a.year)
    for p,value in ((t,"accrued"),(n,"amount")):
        p=p[p.item.str.startswith("property_income_external_")]
        net=net.add(p[p.payer.eq("ROW")].groupby("year")[value].sum(),fill_value=0.)
        net=net.subtract(p[p.payee.eq("ROW")].groupby("year")[value].sum(),fill_value=0.)
    a["gni_property_only_diagnostic"]=a.gdp_nominal+a.year.map(net)
    rows.append(a[["year","real_gdp","gdp_nominal","gg_pb","HH_consumption","HH_cash_resource","I_firm","capital_close",
                   "payables_close","repaid","new_unpaid","uncovered_need","gni_property_only_diagnostic"]].assign(mode=mode))
z=pd.concat(rows,ignore_index=True)
z.to_csv(out/"Stage_Comparison.csv",index=False)
old,new=z[z["mode"].eq("prior")].set_index("year"),z[z["mode"].eq("opening")].set_index("year")
for col in ("real_gdp","gdp_nominal","HH_consumption","I_firm","payables_close"):
    near("opening-only "+col,new[col]-old[col])
print(z.query("year in [2027,2055]")[["mode","year","real_gdp","gdp_nominal","gg_pb","payables_close","gni_property_only_diagnostic"]].to_string(index=False))
print(z.groupby("mode")[["repaid","new_unpaid","uncovered_need"]].sum().to_string())
print("coupon totals",coupon.groupby("holder")[["matched","paid","new_unpaid"]].sum().to_dict())
print("equity growth",eq[["assets_close","liabilities_close","combined_position_close"]].iloc[-1].to_dict())
