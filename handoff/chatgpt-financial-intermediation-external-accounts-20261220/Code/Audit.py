"""Independent income, banking and external-position bridges for accepted trials."""
from pathlib import Path
import sys

import pandas as pd

run, interest, prior, out = map(Path, sys.argv[1:])
tol=1e-8

def read(root,name):
    return pd.read_csv(root/(name+".csv"))

def near(label, s):
    maximum = s.abs().max()
    print(label, maximum)
    assert pd.notna(maximum) and maximum<tol, (label,maximum)

l=read(run,"ledger")
cash=read(run,"Cash_Annual").fillna(0).set_index("year")
j=read(run,"accounting_journal")
rep=read(run,"repayments")
b=read(run,"Balance_Sheets")

modeled=read(run,"Direct_Interest_Basis")
match=l[l.item.str.startswith("direct_")].assign(instrument=lambda d:d.item.str.split("_").str[1])
m=modeled.merge(match.groupby(["year","payer","payee","instrument"])[["accrued","paid"]].sum().reset_index(),
                on=["year","payer","payee","instrument"],how="left",validate="one_to_one").fillna(0)
near("direct accrual vs bilateral envelope",m.matched-m.accrued)
assert (m.paid>=-tol).all() and (m.paid<=m.accrued+tol).all()
m["unpaid"]=m.accrued-m.paid
m.to_csv(out/"Bilateral_Interest.csv",index=False)

def ledger_net(t, account, value):
    return t[t.payee.eq(account)].groupby("year")[value].sum().subtract(
        t[t.payer.eq(account)].groupby("year")[value].sum(),fill_value=0.)

bank=pd.DataFrame(index=cash.index)
for basis in ("accrued","paid"):
    for sector in ("FIN","HH","NFC"):
        bank[f"direct_net_{sector}_{basis}"]=ledger_net(match,sector,basis)
    bank[f"fiscal_interest_net_FIN_{basis}"]=ledger_net(l[l.item.str.startswith("gg_interest")],"FIN",basis)
    bank[f"unmatched_property_net_FIN_{basis}"]=ledger_net(l[l.item.str.startswith("property_income")],"FIN",basis)
for instr,column,other_side in (("DEP","liability","asset"),("LOAN","asset","liability"),("BOND","asset","liability")):
    z=b[b.instrument.eq(instr)]
    fin=z[z.sector.eq("FIN")].set_index("year")
    others=z[z.sector.ne("FIN")].groupby("year").sum(numeric_only=True)
    bank[f"fin_{instr}_close"]=fin[f"close_{column}"]
    bank[f"fin_{instr}_change"]=fin[f"close_{column}"]-fin[f"open_{column}"]
    counterpart=others[f"close_{other_side}"]
    if instr=="BOND":
        counterpart=counterpart-others.close_asset
    bank[f"fin_{instr}_counterpart_gap"]=fin[f"close_{column}"]-counterpart
    near(instr+" FIN counterpart",bank[f"fin_{instr}_counterpart_gap"])
bank.to_csv(out/"Intermediary_Bridge.csv")

# Present trade, primary/secondary income and capital transfers independently.
def kind(item):
    if item.startswith(("property_income","gg_interest")):
        return "primary_income"
    if item.startswith("gov_current_transfer_abroad"):
        return "public_transfer_current_capital_mixed"
    if item.startswith(("other_current","gov_social_assistance")):
        return "secondary_income"
    if item.startswith("capital_transfer"):
        return "capital_transfer"
    if item.startswith(("exports","import_content_of_exports")) or item.endswith("_import_content"):
        return "goods_services"
    return "unclassified"
row=l[l.payer.eq("ROW") ^ l.payee.eq("ROW")].copy()
row["class"]=row.item.map(kind)
row["domestic_sign"]=row.payer.eq("ROW").astype(int)*2-1
for k in ("accrued","paid"):
    row[k+"_domestic_net"]=row[k]*row.domestic_sign
row.to_csv(out/"External_Transaction_Classes.csv",index=False)
x=j[j.sector.eq("ROW")].set_index("year")
e=pd.DataFrame(index=cash.index)
for name in ("accrued","paid"):
    categories=row.pivot_table(index="year",columns="class",values=name+"_domestic_net",aggfunc="sum").fillna(0)
    e=e.join(categories.add_prefix(name+"_")).fillna(0)
e["row_domestic_bank_deposits"]=cash.dep_ROW
e["domestic_claims_on_row_trade_arrears"]=cash.get("pay_ROW",0.)
e["row_claims_on_domestic_trade_arrears"]=cash.get("recv_ROW",0.)
e["net_identified_external_position"] = (e.domestic_claims_on_row_trade_arrears-e.row_claims_on_domestic_trade_arrears
                                         -e.row_domestic_bank_deposits)
opening=b[b.instrument.eq("DEP")&b.sector.eq("ROW")].set_index("year").open_asset
e["position_open"]=e.net_identified_external_position.shift()
e.iloc[0,e.columns.get_loc("position_open")]=-opening.iloc[0]
e["position_change"]=e.net_identified_external_position-e.position_open
e["domestic_cash_net"]=-x.cash_net
e["domestic_net_old_repayment"]=-x.repayment_net
e["net_recognized_crossborder_accrual"]=-x.transformed_net+x.closure_memo_net
e["legacy_bop_cash_supply"]=cash.bop_ca_financed
e["identified_deposit_change"]=e.row_domestic_bank_deposits-opening
e["deposit_bridge_gap"]=e.identified_deposit_change+x.cash_net*-1+x.repayment_net*-1-x.financing_net
e["recognized_external_wealth_gap"]=e.position_change-e.net_recognized_crossborder_accrual
near("ROW own-cash funding identity",e.deposit_bridge_gap)
near("ROW instrument position vs recognized flow",e.recognized_external_wealth_gap)
near("forced financing retired",e.legacy_bop_cash_supply)
e.to_csv(out/"External_Position_Bridge.csv")

rows=[]
fields=["year","real_gdp","gdp_nominal","gg_pb","HH_disposable","HH_cash_resource","HH_consumption","I_firm","capital_close","defl"]
for name,path in (("prior",prior),("interest",interest),("full",run)):
    a=read(path,"Kernel_ON_Annual")[fields]
    cs=read(path,"Cash_Annual")
    fs=read(path,"Kernel_ON_Fiscal").query("scope == 'GENERAL_GOVERNMENT'")[["year","uncovered_need"]]
    a=a.merge(cs[["year","new_unpaid","repaid","payables_close","dep_UNID","bop_ca_financed"]],on="year")
    rows.append(a.merge(fs,on="year").assign(mode=name))
comparison=pd.concat(rows)
comparison.to_csv(out/"Stage_Comparison.csv",index=False)
print(comparison[comparison.year.isin((2027,2055))][["year","mode","real_gdp","gdp_nominal","gg_pb"]].to_string(index=False))
print("full 2055 identified external",e.iloc[-1][["row_domestic_bank_deposits","domestic_claims_on_row_trade_arrears","row_claims_on_domestic_trade_arrears","net_identified_external_position"]].to_dict())
print("full cumulative direct interest",m.groupby("instrument")[["accrued","paid","unpaid"]].sum().to_dict())
