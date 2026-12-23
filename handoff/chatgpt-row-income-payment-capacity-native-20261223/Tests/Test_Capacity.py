import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"Code"))

from NativeROWCapacity import check_capacity, opening_plan, receipt_class, reserve_waterfall
from rowcap import carry, exchange_cash, income_account, issue

assert receipt_class("HH","ROW","trade_import_content") == "trade_import_content"
assert receipt_class("UNID","ROW","trade_import_content") == "unidentified"
assert receipt_class("HH","ROW","UNIDENTIFIED") == "unidentified"
claims = [(0,6.),(1,7.)]
assert opening_plan(0.,3.,2.,claims)["claims_paid"] == 0.
assert income_account({"memo":(100.,"ESTIMATED"),"missing":(None,"UNID")})["spendable_cash"] == 0.
first = reserve_waterfall(1.,9.,3.,2.,claims)
assert (first["coupon_paid"],first["redemption_paid"],first["claims_paid_by_year"]) == (3.,2.,[(0,5.),(1,0.)])
assert first == reserve_waterfall(1.,9.,3.,2.,claims)
assert claims == [(0,6.),(1,7.)]
assert first["claims_unpaid_by_year"] == [(0,1.),(1,7.)]
assert reserve_waterfall(0.,2.,3.,2.,claims)["coupon_unpaid"] == 1.
assert carry(1.,2.,3.,4.) == {"coupon_due":4.,"redemption_due":6.}
assert issue(15.,25.,0.) == exchange_cash(15.) == 0.
try:
    check_capacity(0.,1.,2.)
except ValueError:
    pass
else:
    raise AssertionError("unfunded payment accepted")
print("PASS source eligibility, opening information, contract priority, carry, independent issue, no trial side effects")

if len(sys.argv) > 1:
    sys.path.insert(0,sys.argv[1])
    from NativeROW import clear_rows
    rows=[("HH","ROW","consumption_import_content",6.),
          ("CLR","ROW","other_current_transfers_to_abroad",20.),
          ("ROW","HH","__ROW_OLD:BOND:coupon:0",3.),
          ("ROW","HH","__ROW_OLD:BOND:principal:0",2.),
          ("ROW","NFC","__ROW_OLD:0",4.),
          ("ROW","NFC","exports",10.)]
    opening={"HH":10.,"ROW":0.,"CLR":20.}
    parties=["CLR","HH","NFC","ROW"]
    inputs=dict(mode="ON",opening_actual=0.,restriction_open=0.,opening_financing=0.)
    got,_=clear_rows(rows,opening,parties,"PROPORTIONAL",rowcap=inputs)
    assert got==[6.,20.,3.,2.,1.,0.],got
    assert inputs["eligible_cash"]==6. and inputs["excluded_cash"]==20.
    plain,_=clear_rows(rows,opening,parties,"PROPORTIONAL")
    audit,_=clear_rows(rows,opening,parties,"PROPORTIONAL",
         rowcap=dict(mode="AUDIT",opening_actual=0.,restriction_open=0.,opening_financing=0.))
    assert audit==plain and audit[-1]==10.
    print("PASS native clearing route with both eligible and excluded settlement sources")
