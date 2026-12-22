"""Apply the fixed Claude diagnostic to one observed annual state only."""
from pathlib import Path
import sys
import pandas as pd

out=Path(sys.argv[1])
sys.path.insert(0,sys.argv[2])
from waterfall import waterfall

row=pd.read_csv(out/"Debt_Annual.csv").query("series == 'CAP_ON1_N3_BOTH_ANCHOR' and year == 2041").iloc[0]
before_credit=row.cash_before_credit+row.legacy_credit_room
assert abs(before_credit)<1e-8
args=(row.operating_cash_raw,row.inc_due_total,row.inc_funds_r2,row.credit_request,row.bank_credit_cap_liquidity)
observed=waterfall(*args)
assert abs(observed["paid"]-row.inc_principal_paid)<1e-8
assert abs(observed["approved"]-row.credit_approval)<1e-8
pd.DataFrame([dict(mode=mode,status="STATIC_FIXED_INPUTS",**waterfall(*args,mode=mode))
              for mode in ("EXISTING","MAINTENANCE_FIRST")]).to_csv(out/"Static_Waterfall_2041.csv",index=False)
