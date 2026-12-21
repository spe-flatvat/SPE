"""Tie anchor raw accrual, settlement, noncash and funding rows to origin."""
import sys
from pathlib import Path

import pandas as pd

runs,out=map(Path,sys.argv[1:])
names=("SQ_BS","F_BS","N3_BS","N3_BOTH_BS")
files={
 "Transactions":"NATIVE_ACCRUAL",
 "ledger":"FCE_CASH",
 "noncash":"FCE_NONCASH",
 "unpaid_lines":"FCE_UNPAID",
 "repayments":"FCE_OLD_CASH",
 "Financial_Movements":"NATIVE_FINANCE",
 "memo_closure_residual":"FCE_MEMO"
}
raw=[]
for path,layer in files.items():
    frames=[pd.read_csv(runs/series/(path+".csv"),float_precision="round_trip").query("year==2026")
            .reset_index(drop=True) for series in names]
    common=frames[0]
    for frame in frames[1:]:
        pd.testing.assert_frame_equal(common,frame,check_exact=True)
    common=common.copy()
    common.insert(0,"event_id",[f"{layer}:2026:{i}" for i in range(1,len(common)+1)])
    common.insert(1,"phase",layer)
    common.insert(2,"origin_file",path+".csv")
    raw.append(common)
pd.concat(raw,ignore_index=True).to_csv(out/"Common_Anchor_Event_Ledger.csv",index=False)

u=pd.read_csv(out/"UNID_Annual.csv").query("series=='SQ_BS' and year==2026").iloc[0]
e=pd.read_csv(out/"UNID_2026_Transactions.csv").query("series=='SQ_BS'")
alloc=e[e.evidence.eq("EXISTING_GDP_SCALED_ALLOCATION")].cash.sum()
shortfall=e.loc[e.stage.eq("FCE_CASH"),"unid_sign"].mul(
    (e.amount-e.cash).where(e.stage.eq("FCE_CASH"))).sum()
natives=e[e.stage.eq("NATIVE_ACCRUAL")]
rows=[
 ("OPEN_2026",u.deposit_open,u.deposit_open,"UNID was initially empty"),
 ("ORIGINAL_ACCRUAL_NET",u.accrual_original_net,u.deposit_open+u.accrual_original_net,
  "Signed net of five native anchor transactions"),
 ("NONCASH_REMOVAL",-u.noncash_removed_net,u.deposit_open+u.accrual_original_net-u.noncash_removed_net,
  "240 expenditure remainder and 2.210336746989 imputed contributions"),
 ("EXISTING_GOV_PAYEE_SPLIT",-alloc,u.deposit_open+u.accrual_cash_basis_net,
  "Existing household assistance and foreign transfers allocated by GDP ratios"),
 ("UNPAID_RECEIVABLE",-shortfall,u.deposit_open+u.cash_net,
  "Social security current unpaid amount"),
 ("OLD_AND_FINANCING",u.cash_old+u.financing_net,u.deposit_close,"No old cash or UNID financing"),
]
d=pd.DataFrame(rows,columns=["stage","increment","running_value","basis"])
assert abs(d.increment.sum()-u.deposit_close)<1e-8
assert abs((natives.amount*natives.unid_sign).sum()-u.accrual_original_net)<1e-8
assert abs(u.accrual_original_net-u.noncash_removed_net-alloc-u.accrual_cash_basis_net)<1e-8
assert abs(u.accrual_cash_basis_net-shortfall-u.cash_net)<1e-8
d.to_csv(out/"UNID_Anchor_Waterfall.csv",index=False)
print("Common anchor layers byte-independent equality",len(raw),"and UNID waterfall closes")
