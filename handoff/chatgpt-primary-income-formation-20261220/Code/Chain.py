"""Trace the transmission across ROW, CLR and domestic debtors."""
from pathlib import Path
import sys
import pandas as pd

prior, classified, full, out=map(Path,sys.argv[1:])
tables=[]
for tag, d in (("prior",prior),("classify",classified),("full",full)):
    for filename,value,basis in (("Transactions","amount_nominal_trn","original_accrual"),
                                  ("ledger","paid","paid"),
                                  ("unpaid_lines","unpaid","new_unpaid"),
                                  ("memo_closure_residual","amount","closure_memo")):
        t=pd.read_csv(d/(filename+".csv"))
        t=t[t.item.str.startswith(("property_income","gg_interest","direct_deposit_interest","direct_loan_interest"))|
            (t.payer.isin(["ROW","NFC"])&t.payee.isin(["ROW","NFC","GOV","CLR"]))].copy()
        row=t.groupby(["year","payer","payee","item"])[value].sum().reset_index().rename(columns={value:"amount"})
        tables.append(row.assign(stage=tag,basis=basis))
x=pd.concat(tables,ignore_index=True)
x.to_csv(out,index=False)
u=x[x.basis.eq("new_unpaid")&x.payer.isin(["ROW","NFC"])]
print(u.groupby(["stage","payer"]).amount.sum().to_string())
print(x[(x.item.str.startswith("property_income_"))&x.basis.eq("paid")].groupby(["stage","payer"]).amount.sum().to_string())
