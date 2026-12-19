"""Bridge accepted domestic payments and the separate gross external portfolio."""
from pathlib import Path
import sys
import pandas as pd

run, opening, prior, data, out = map(Path,sys.argv[1:])
tol=1e-8

def read(root,name):
    return pd.read_csv(root/(name+".csv"))

def check(name, series):
    m=series.abs().max()
    print(name,m)
    assert pd.notna(m) and m<tol, (name,m)

cash=read(run,"Cash_Annual").fillna(0).set_index("year")
bal=read(run,"Balance_Sheets")
journal=read(run,"accounting_journal").query("sector == 'ROW'").set_index("year")
led=read(run,"ledger")
raw=read(run,"Transactions")
unpaid=read(run,"unpaid_lines")
repaid=read(run,"repayments")
offset=read(run,"trade_offset").set_index("year")
source=read(data,"Opening_IIP").set_index(["side","instrument"])
external=raw[(raw.payer.eq("ROW") ^ raw.payee.eq("ROW"))].copy()
foreign=led[(led.payer.eq("ROW") ^ led.payee.eq("ROW"))].copy()
def kind(item):
    if item in ("exports","import_content_of_exports") or item.endswith("_import_content"):
        return "goods_services"
    if item.startswith(("property_income","gg_interest")):
        return "primary_income"
    if item.startswith("gov_current_transfer_abroad"):
        return "public_transfer_current_capital_mixed"
    if item.startswith(("other_current","gov_social_assistance")):
        return "secondary_income"
    return "unclear"
for t,column in ((external,"amount_nominal_trn"),(foreign,"paid")):
    t["category"]=t.item.map(kind)
    t["domestic_net"]=t[column]*(t.payer.eq("ROW").astype(int)*2-1)
flows=external.groupby(["year","category","item","payer","payee"])[["amount_nominal_trn","domestic_net"]].sum()
paid=foreign.groupby(["year","category","item","payer","payee"])[["paid","domestic_net"]].sum()
flows.join(paid, how="outer",lsuffix="_gross_accrual",rsuffix="_cash").fillna(0.).to_csv(out/"External_Gross_Claims.csv")

# The two legs of set-off must fit inside their original gross claims.
for i,p,q in (("exports","ROW","NFC"),("import_content_of_exports","NFC","ROW")):
    t=external[external.item.eq(i)&external.payer.eq(p)&external.payee.eq(q)]
    gross=t.groupby("year").amount_nominal_trn.sum().reindex(cash.index,fill_value=0.)
    assert ((gross-offset.symmetric_setoff)>=-tol).all()
check("no automatic BOP financing",cash.bop_ca_financed)

dep=bal[bal.sector.eq("ROW")&bal.instrument.eq("DEP")].set_index("year")
e=pd.DataFrame(index=cash.index)
e["row_domestic_deposit_open"]=dep.open_asset
e["row_domestic_deposit_close"]=dep.close_asset
e["recognized_current_domestic_net"]=-journal.transformed_net+journal.closure_memo_net
e["cash_current_domestic_net"]=-journal.cash_net
e["cash_old_domestic_net"]=-journal.repayment_net
e["setoff_each_leg"]=offset.symmetric_setoff
e["row_payables_close"]=cash.get("pay_ROW",0.)
e["row_receivables_close"]=cash.get("recv_ROW",0.)
e["identified_close"]=e.row_payables_close-e.row_receivables_close-dep.close_asset
e["identified_open"]=e.identified_close.shift(fill_value=-dep.open_asset.iloc[0])
e["identified_delta"]=e.identified_close-e.identified_open
e["unexplained"]=e.identified_delta-e.recognized_current_domestic_net
e["bank_deposit_liability_transfer"]=dep.close_asset-dep.open_asset
e["open_deposit_unexplained"]=e.bank_deposit_liability_transfer-journal.cash_net-journal.repayment_net-journal.financing_net
check("deposit liability movement",e.open_deposit_unexplained)
check("recognized gross counterparty wealth",e.unexplained)
e.to_csv(out/"External_Recognized_Bridge.csv")
# Model trade credit and other receivables/payables are independent dated
# claims. Carry stock by origin flow, not by targeting an observed endpoint.
def cum(side):
    q="payer" if side=="assets" else "payee"
    n=unpaid[unpaid[q].eq("ROW")].copy()
    p=repaid[repaid[q].eq("ROW")].copy()
    values={}
    for cat in ("trade_advances","other_accounts"):
        nmask=n.item.map(kind).eq("goods_services")
        pmask=p.item.map(kind).eq("goods_services")
        if cat=="other_accounts":
            nmask,pmask=~nmask,~pmask
        add=n[nmask].groupby("year").unpaid.sum().reindex(cash.index,fill_value=0.)
        sub=p[pmask].groupby("year").paid.sum().reindex(cash.index,fill_value=0.)
        values[cat]=add-sub
    return values

portfolio=[]
for side in ("assets","liabilities"):
    instruments=source.loc[side]
    changes=cum(side)
    positions=instruments["2025_end_trn"].drop("published_total").to_dict()
    # Keep the official source's publication rounding explicitly identified.
    positions["source_rounding"] = float(instruments.at["published_total","2025_end_trn"]-sum(positions.values()))
    for year in cash.index:
        for item in positions:
            delta=0.
            if item in changes:
                delta=changes[item].loc[year]
            if side=="liabilities" and item=="currency_deposits":
                delta=e.loc[year,"bank_deposit_liability_transfer"]
            initial=positions[item]
            positions[item]=initial+delta
            portfolio.append((year,side,item,initial,delta,0.,0.,positions[item]))
p=pd.DataFrame(portfolio,columns=["year","side","instrument","opening","financial_transactions",
                                  "fx_price_revaluation","other_changes","closing"])
p.to_csv(out/"National_Opening_With_Identified_Changes.csv",index=False)
net=p.groupby(["year","side"])[["opening","financial_transactions","fx_price_revaluation","other_changes","closing"]].sum()
net=net.xs("assets",level="side")-net.xs("liabilities",level="side")
check("national opening plus modeled increment vs recognized flow",net.financial_transactions-e.identified_delta)
net["unmodeled_national_flows"] = "UNESTIMATED"
net.to_csv(out/"NIIP_Observed_Opening_Plus_Model_Changes.csv")
# Replay the official estimate and preserve its own published rounding.
obs=pd.DataFrame([
 ("assets",1664.274,1805.634,-53.961,12.281,183.040),
 ("liabilities",1126.174,1243.884,-83.645,-1.140,202.496),
 ("net",538.101,561.750,29.684,13.422,-19.456),
],columns=["side","observed_2024","observed_2025","observed_transactions","observed_fx","observed_other"])
obs["published_rounding"]=obs.observed_2025-obs.observed_2024-obs.observed_transactions-obs.observed_fx-obs.observed_other
assert obs.published_rounding.abs().max()<=.002
obs.to_csv(out/"Observed_IIP_2025_Changes.csv",index=False)

comparison=[]
for mode,root in (("prior",prior),("opening",opening),("opening_and_setoff",run)):
    a=read(root,"Kernel_ON_Annual")
    c=read(root,"Cash_Annual")
    f=read(root,"Kernel_ON_Fiscal").query("scope=='GENERAL_GOVERNMENT'")
    comparison.append(a[["year","real_gdp","gdp_nominal","gg_pb","HH_consumption","I_firm","HH_cash_resource"]]
                      .merge(c[["year","new_unpaid","repaid","payables_close","bop_ca_financed","dep_UNID"]],on="year")
                      .merge(f[["year","uncovered_need"]],on="year").assign(mode=mode))
comparison=pd.concat(comparison)
comparison.to_csv(out/"Stage_Comparison.csv",index=False)
print(comparison.query("year in [2027,2055]")[["mode","year","real_gdp","gdp_nominal","gg_pb","payables_close"]].to_string(index=False))
print("setoff per leg",e.setoff_each_leg.sum(),"starting ROW cash",dep.open_asset.iloc[0])
print("cumulative",comparison.groupby("mode")[["new_unpaid","repaid","uncovered_need"]].sum().to_string())
print("ending modeled-only and observed opening overlay",e.identified_close.iloc[-1],net.closing.iloc[-1])
