"""Classify accepted and unpaid legs for the ROW/NFC settlement chain."""
from pathlib import Path
import sys
import pandas as pd

prior, opening, full, out = map(Path, sys.argv[1:])
def read(d,name):return pd.read_csv(d/(name+".csv"))
def category(item):
    if item=="exports" or item.endswith("_import_content") or item=="import_content_of_exports":
        return "goods_services"
    if item.startswith(("property_income","gg_interest","direct_")):
        return "primary_income"
    if item.startswith(("other_current","gov_current_transfer_abroad")):
        return "transfers"
    return "other"
tables=[]
for label, d in (("prior",prior),("opening",opening),("full",full)):
    for filename,c,tag in (("Transactions","amount_nominal_trn","original_accrual"),
                           ("ledger","paid","cash_paid"),("unpaid_lines","unpaid","new_unpaid"),
                           ("repayments","paid","repayment")):
        t=read(d,filename)
        t=t[t.payer.isin(["ROW","NFC"])|t.payee.isin(["ROW","NFC"])].copy()
        t["group"]=t.item.map(category)
        s=t.groupby(["year","payer","payee","group","item"])[c].sum().reset_index()
        tables.append(s.rename(columns={c:"amount"}).assign(basis=tag,stage=label))
z=pd.concat(tables,ignore_index=True)
z.to_csv(out/"ROW_NFC_Chain.csv",index=False)
print(z[z.basis.eq("new_unpaid")&z.payer.isin(["ROW","NFC"])].groupby(["stage","payer","group"]).amount.sum().round(4).to_string())
print(z[z.stage.eq("full")&z.basis.eq("original_accrual")&z.group.eq("primary_income")&(z.payer.eq("ROW")|z.payee.eq("ROW"))].groupby(["payer","payee","item"]).amount.sum().round(4).to_string())
