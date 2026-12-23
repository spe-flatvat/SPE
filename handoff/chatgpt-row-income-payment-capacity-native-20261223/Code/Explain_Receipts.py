"""Classify fixed-rule native cash payments before applying the candidate."""
import sys
from pathlib import Path

import pandas as pd

path,out=map(Path,sys.argv[1:])
ledger=pd.read_csv(path/"ledger.csv")
ledger=ledger.loc[ledger.year.between(2039,2043)&ledger.payee.eq("ROW")].copy()
ledger["source_group"]="other_named_model_receipt"
ledger.loc[ledger.item.str.contains("import_content"),"source_group"]="identified_import_content"
ledger.loc[ledger.item.eq("import_content_of_exports"),"source_group"]="linked_import_from_export_production"
ledger.loc[ledger.payer.isin(["CLR","UNID"]),"source_group"]="underlying_payer_unidentified"
ledger.loc[ledger.item.str.contains("definition_unidentified"),"source_group"]="underlying_payer_unidentified"
ledger.groupby(["year","payer","item","source_group"],as_index=False)[["accrued","paid"]].sum().to_csv(out/"OFF_Receipt_Counterparts.csv",index=False)
total=ledger.pivot_table(index="year",columns="source_group",values="paid",aggfunc="sum",fill_value=0)
total["total_current_native_receipts"]=total.sum(axis=1)
total["unidentified_share"]=total["underlying_payer_unidentified"]/total["total_current_native_receipts"]
total.to_csv(out/"OFF_Receipt_Decomposition.csv")
print(total.round(5).to_string())
