"""Trace source property claims, each settlement basis and the equity counterpart."""
from pathlib import Path
import sys
import pandas as pd

run, classify, prior, data, out=map(Path,sys.argv[1:])
tol=1e-8
reinvest="property_income_external_direct_reinvested"
legacy=("property_income_from_abroad","property_income_to_abroad")
prefix="property_income_external_"

def read(d,n):
    return pd.read_csv(d/(n+".csv"))

def near(name,s):
    error=s.abs().max()
    assert pd.notna(error) and error<tol,(name,error)
    print(name,error)

l=read(run,"ledger")
raw=read(run,"Transactions")
nc=read(run,"noncash")
memo=read(run,"memo_closure_residual")
unpaid=read(run,"unpaid_lines")
repay=read(run,"repayments")
a=read(run,"Kernel_ON_Annual").set_index("year")
eq=read(run,"reinvest_equity").set_index("year")
j=read(run,"accounting_journal").query("sector=='ROW'").set_index("year")
a4=read(data,"SNA_Primary_FY2024").set_index("cell")
bop=read(data,"BOP_Primary_FY").set_index("item")
for d,cell,col in (("credit","AF10","fy2024_credit"),("debit","AF18","fy2024_debit")):
    print(d,"SNA property",a4.at[cell,"amount_trn"],"BOP investment total",bop.at["investment_total",col])
s=read(prior,"Transactions")
for label in legacy:
    print("prior legacy cumulative",label,s.loc[s.item.eq(label),"amount_nominal_trn"].sum())
a["legacy_property_receivable"]=raw[raw.item.eq(legacy[0])].groupby("year").amount_nominal_trn.sum()
a["legacy_property_payable"]=raw[raw.item.eq(legacy[1])].groupby("year").amount_nominal_trn.sum()
scale=a.gdp_nominal/642.4147
near("old source formula credit",a.legacy_property_receivable-scale*a4.at["AF10","amount_trn"])
near("old source formula debit",a.legacy_property_payable-scale*a4.at["AF18","amount_trn"])

x=l[l.item.str.startswith(prefix)].groupby(["year","payer","payee","item"])[["accrued","paid"]].sum()
x=x.join(nc[nc.item.eq(reinvest)].groupby(["year","payer","payee","item"]).amount.sum().rename("noncash"),how="outer").fillna(0.)
x=x.join(unpaid[unpaid.item.str.startswith(prefix)].groupby(["year","payer","payee","item"]).unpaid.sum()
         .rename("new_unpaid"),how="outer").fillna(0.)
x=x.join(memo[memo.item.str.startswith(prefix)].groupby(["year","payer","payee","item"]).amount.sum()
         .rename("memo_unpaid"),how="outer").fillna(0.)
x=x.join(repay[repay.item.str.startswith(prefix)].groupby(["year","payer","payee","item"]).paid.sum()
         .rename("old_repayment"),how="outer").fillna(0.)
x["gross_legacy_attributed"]=x.accrued+x.noncash
for side,key in (("ROW", "legacy_property_receivable"),("CLR","legacy_property_payable")):
    gross=x.xs(side,level="payer").groupby("year").gross_legacy_attributed.sum()
    near(f"{side} accrual after classification",gross-a[key])
near("cash arrears and memo disposition",x.accrued-x.paid-x.new_unpaid-x.memo_unpaid)
x.to_csv(out/"Primary_Claims_Lifecycle.csv")

credit=x.xs("ROW",level="payer").groupby("year").sum()
debit=x.xs("CLR",level="payer").groupby("year").sum()
y=credit.add_prefix("credit_").join(debit.add_prefix("debit_"))
near("reinvest credit equality",y.credit_noncash-eq.asset_addition)
near("reinvest debit equality",y.debit_noncash-eq.liability_addition)
near("reinvest asset stock bridge",eq.assets_close-eq.assets_open-eq.asset_addition)
near("reinvest liability stock bridge",eq.liabilities_close-eq.liabilities_open-eq.liability_addition)
near("reinvest asset rollover",eq.assets_open-eq.assets_close.shift(fill_value=0.))
near("reinvest liability rollover",eq.liabilities_open-eq.liabilities_close.shift(fill_value=0.))
near("noncash reinvest not cleared",l[l.item.eq(reinvest)].groupby("year").paid.sum().reindex(y.index,fill_value=0.))
y["gdp_nominal"]=a.gdp_nominal
y["gni_property_only_diagnostic"]=a.gdp_nominal+y.credit_gross_legacy_attributed-y.debit_gross_legacy_attributed
y["sna_compensation_net_observed_scaled_separate"]=scale*(a4.at["AF9","amount_trn"]-a4.at["AF17","amount_trn"])
y["gni_with_sna_compensation_diagnostic"]=y.gni_property_only_diagnostic+y.sna_compensation_net_observed_scaled_separate
y["domestic_current_net_property_cash"]=y.credit_paid-y.debit_paid
y.to_csv(out/"Primary_Annual_GNI_Bridge.csv")

c=read(run,"Cash_Annual").fillna(0).set_index("year")
d=read(run,"Balance_Sheets").query("instrument=='DEP' and sector=='ROW'").set_index("year")
near("ROW cash funding",d.close_asset-d.open_asset-j.cash_net-j.repayment_net-j.financing_net)
near("automatic BOP supply",c.bop_ca_financed)
eq["settlement_position_close"]=c.get("pay_ROW",0.)-c.get("recv_ROW",0.)-d.close_asset
eq["settlement_position_open"]=eq.settlement_position_close.shift(fill_value=-d.open_asset.iloc[0])
eq["settlement_recognized_financial_flow"]=-j.transformed_net+j.closure_memo_net
eq["with_equity_open"]=eq.settlement_position_open+eq.assets_open-eq.liabilities_open
eq["with_equity_close"]=eq.settlement_position_close+eq.assets_close-eq.liabilities_close
near("external position and all identified flows",
     eq.with_equity_close-eq.with_equity_open-eq.settlement_recognized_financial_flow-eq.asset_addition+eq.liability_addition)
eq.to_csv(out/"External_Reinvest_Position.csv")

rows=[]
for label,d in (("prior",prior),("classify",classify),("full",run)):
    k=read(d,"Kernel_ON_Annual")
    c=read(d,"Cash_Annual")
    f=read(d,"Kernel_ON_Fiscal").query("scope=='GENERAL_GOVERNMENT'")
    u=read(d,"unpaid_lines")
    u=u[u.payer.eq("ROW")&u.item.str.startswith("property_income_")]
    v=u.groupby("year").unpaid.sum().rename("row_property_unpaid")
    rows.append(k[["year","real_gdp","gdp_nominal","gg_pb","HH_cash_resource","HH_consumption","I_firm","capital_close"]]
                .merge(c[["year","new_unpaid","repaid","payables_close","bop_ca_financed"]],on="year")
                .merge(f[["year","uncovered_need"]],on="year").join(v,on="year").fillna({"row_property_unpaid":0.})
                .assign(mode=label))
comparison=pd.concat(rows,ignore_index=True)
comparison.to_csv(out/"Stage_Comparison.csv",index=False)
print(comparison.query("year in [2027,2055]")[["mode","year","real_gdp","gdp_nominal","gg_pb","payables_close"]].to_string(index=False))
print(comparison.groupby("mode")[["row_property_unpaid","new_unpaid","repaid","uncovered_need"]].sum().to_string())
print("reinvest cumulative asset liability",eq.assets_close.iloc[-1],eq.liabilities_close.iloc[-1])
print("external end",eq.settlement_position_close.iloc[-1],eq.with_equity_close.iloc[-1])
