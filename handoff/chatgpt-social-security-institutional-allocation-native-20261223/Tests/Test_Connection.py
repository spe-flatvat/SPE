import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"Code"))
from SSInstitution import ITEM, IDENTIFIED, accept, trace
from ssalloc import TrialLedger

claims = [("SS","NFC",IDENTIFIED,6.),("SS","ROW",IDENTIFIED+"_import_content",2.),
          ("SS","UNID",ITEM,3.)]
result = dict(noncash=[(2040,"SS","UNID",ITEM,3.)],ledger=[],
              repayments=[],unpaid_lines=[],annual={"bop_ca_financed":0.})
row = trace(2040,claims,result,{})
assert (row["identified"],row["original_outlay"],row["unallocated"]) == (8.,11.,3.)
assert row["cash"] == row["institution_debt"] == row["added_gdp_demand"] == 0.
ledger=TrialLedger()
ledger.stage(2040,[{"unallocated":9.}])
ledger.discard()
accept(ledger,2040,row)
assert ledger.committed()==[row]
try:
    accept(ledger,2040,row)
except PermissionError:
    pass
else:
    raise AssertionError("duplicate commit")
for tab in ("ledger","repayments","unpaid_lines"):
    wrong={**result,tab:[(2040,"SS_MED","UNID",ITEM,3.,3.)]}
    try:
        trace(2040,claims,wrong,{})
    except ValueError:
        pass
    else:
        raise AssertionError(tab)
print("PASS: accrual conservation, no settlement or debt, discarded trial, single commit")
