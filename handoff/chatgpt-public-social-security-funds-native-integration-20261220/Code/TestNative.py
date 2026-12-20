"""Independently check scheme cash and counterparty arrears in the adapter."""
from copy import deepcopy
from NativeSS import account
from ss_funds import AssetRegister, Session, household_cash_income

old=dict(year=2026,payer="SS_PEN",payee="HH",item="ss_cash_benefits",amount=6.,out=6.)
remain=dict(old,out=4.)
late=dict(old,year=2027,amount=3.,out=3.)
opening=dict(dep={"SS_PEN":2.,"SS_MED":99.},arrears=[old])
closing=dict(dep={"SS_PEN":0.,"SS_MED":99.},arrears=[remain,late])
native=dict(ledger=[(2027,"NFC","SS_PEN","employer_contribution",8.,8.),
                   (2027,"SS_PEN","HH","ss_cash_benefits",9.,6.),
                   (2027,"SS_PEN","NFC","ss_inkind_market_purchases",2.,2.)],
            repayments=[(2027,"SS_PEN","HH","ss_cash_benefits",2026,2.)])
snapshot=deepcopy((opening,closing,native))
a,b=account(2027,opening,closing,native,{},381.406,"S2")
assert (opening,closing,native)==snapshot
assert a[0]["cash_paid"]==10. and a[0]["unpaid_close"]==7.
assert a[0]["cash_benefits_paid"]==6. and a[0]["in_kind_paid"]==2.
assert a[1]["deposit_close"]==99. and a[0]["reserve_draw"]==0.
assert sum(x["identified_reserve"] for x in a)==260.0757
assert sum(x.get("unassigned_assets",0.) for x in a)+260.0757==381.406
assert b[0]["unpaid_open"]==6. and b[0]["old_repaid"]==2. and b[0]["new_unpaid"]==3.
bad=deepcopy(native)
bad["ledger"].append((2027,"SS_MED","SS_PEN","transfer",1.,1.))
for call,error in (
    (lambda:account(2027,opening,closing,bad,{},381.406,"S2"),PermissionError),
    (lambda:household_cash_income([("inkind_market_purchase",2.)]),PermissionError),
):
    try: call()
    except error: pass
    else: raise AssertionError("illegal operation accepted")
reg=AssetRegister()
reg.register("pension:reserve","PEN",manager="GPIF")
try: reg.register("pension:reserve","GPIF")
except RuntimeError: pass
else: raise AssertionError("double asset registration")
print("PASS bilateral unpaid roll/FIFO evidence, actual cash cap, in-kind isolation, cross-fund refusal, unique ownership")
session=Session()
session.trial(2027,a)
session.discard()
assert not session.committed
session.trial(2027,a)
assert session.commit()
session.trial(2027,a)
try: session.commit()
except RuntimeError: pass
else: raise AssertionError("duplicate year committed")
print("PASS trial discard and duplicate year rejection")
