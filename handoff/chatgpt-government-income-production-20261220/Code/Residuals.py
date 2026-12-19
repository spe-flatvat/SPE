"""Independently explain charge types inside identified and residual government flows."""
from pathlib import Path
import sys
import pandas as pd

run,out=map(Path,sys.argv[1:])
s=pd.read_csv(run/"Fiscal_Source_Components.csv")
f=s[s.scope.ne("SOCIAL_SECURITY")].groupby("year").sum(numeric_only=True)
ss=s[s.scope.eq("SOCIAL_SECURITY")].set_index("year")
g=pd.read_csv(run/"Government_Upstream.csv").set_index("year")
b=pd.DataFrame(index=g.index)
b["outside_ss_benefits"]=f[["pension","medical","care","other_benefits"]].sum(axis=1)
b["other_expense"]=f.other_expense
b["other_nonfinancial_out"]=s[s.scope.ne("SOCIAL_SECURITY")].assign(value=s.other_nonfinancial.clip(lower=0)).groupby("year").value.sum()
b["consolidation_adjustment"]=-ss.transfer_out
b["already_identified_subsidies"]=-g.subsidies
b["unidentified_before_settlement"]=b.sum(axis=1)
b["native_claim"]=g.unknown
b["residual"]=b.unidentified_before_settlement-b.native_claim
assert b.residual.abs().max()<1e-8
t=pd.read_csv(run/"ledger.csv")
for name in ("gov_other_outlay_not_purchase_unidentified_payee","gov_social_assistance_cash_identified","gov_current_transfer_abroad_identified"):
    b[name+"_paid"]=t[t.payer.eq("GOV")&t.item.eq(name)].groupby("year").paid.sum()
b.to_csv(out/"Government_Residual_Costs.csv")
i=pd.DataFrame(index=g.index)
i["source_other_revenue"]=s.groupby("year").other_revenue.sum()
i["other_nonfinancial_receipts"]=s.assign(value=(-s.other_nonfinancial).clip(lower=0)).groupby("year").value.sum()
i["native_claim"]=g.unknown_revenue
i["residual"]=i.source_other_revenue+i.other_nonfinancial_receipts-i.native_claim
assert i.residual.abs().max()<1e-8
i.to_csv(out/"Government_Residual_Receipts.csv")
p=t[t.item.str.contains("property_income|gg_interest|government_dividends|income_unidentified|government_land_rent")]
p.groupby(["year","payer","payee","item"])[["accrued","paid"]].sum().to_csv(out/"Property_Income_Claims.csv")
print("remaining flows by independent source components",b.residual.abs().max(),i.residual.abs().max())
