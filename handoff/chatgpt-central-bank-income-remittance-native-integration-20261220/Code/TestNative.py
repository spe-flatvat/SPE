from decimal import Decimal
from fin_sector import new_book, set_, get
from NativeCB import opening, trial, close
from central_bank import settle_interest_reserve_credit, appropriation, FlowRegister
import os
import json

def make(cash):
    b=new_book()
    for s,k,i,x in (("BOJ","COUPON_CUSTODY","A",cash),("BANK","COUPON_CUSTODY","L",cash),
                    ("BOJ","RESERVES","L",394.859),("BANK","RESERVES","A",394.859)):
        set_(b,s,k,i,x)
    return b

def eq(x,y): assert abs(x-y)<1e-10,(x,y)
b=make(5.)
one,t1,j1=trial("J1",opening(),b,{"BOJ":(3.,2.)})
eq(t1["tax_paid"],.0708);eq(t1["remit_paid"],0.)
two,t2,j2=trial("J1",one,make(t1["custody_close"]),{"BOJ":(2.,2.)})
eq(t2["remit_paid"],(3.-.0708)*.95)
assert t2["remit_unpaid_close"]>0.
zero,t,j=trial("J2",opening(),make(0.),{"BOJ":(0.,0.)})
eq(t["interest_unpaid_close"],394.859*.005475)
assert t["carried_loss_close"]>0. and t["remit_declared"]==0.
os.environ["SPE_CB_SETOFF"]="DIAGNOSTIC"
limited,t,j=trial("J2B",zero,make(1.),{"BOJ":(3.,2.)})
eq(t["interest_setoff"],1.);eq(t["remit_paid"]+t["tax_paid"],0.)
adj=close(make(3.),t,limited)
eq(get(adj,"BOJ","RESERVES","L"),394.859)
eq(get(adj,"BOJ","COUPON_CUSTODY","A"),2.)
try: 
    trial("J2B",zero,{"BOJ":b["BOJ"]}, {"BOJ":(0.,0.)})
except ValueError:
    pass
else:
    raise AssertionError("unpaired custody permitted")
try:
    settle_interest_reserve_credit(b,1.)
except PermissionError:
    pass
else:
    raise AssertionError("automatic reserve supply allowed")
tbook=make(0.)
set_(tbook,"BOJ","INT_PAYABLE","L",1.)
set_(tbook,"BANK","INT_RECV","A",1.)
reserve=settle_interest_reserve_credit(tbook,.5,allow_new_reserves=True)
eq(get(reserve,"BOJ","RESERVES","L"),395.359)
reg=FlowRegister();reg.register("receipt","government",1.)
try: reg.register("receipt","cash",1.)
except RuntimeError: pass
else: raise AssertionError("duplicated revenue")
v=json.load(open("cb/Data/Hand_Vectors.json"))["H9_observed_rule"]
surplus,div,reported=(Decimal(str(v[k])) for k in ("surplus_oku","dividend_oku","remit_oku"))
decimal_gap=abs(surplus*Decimal(".95")-div-reported)
assert decimal_gap==Decimal(".20")
float_gap=abs(appropriation(v["surplus_oku"],.05,v["dividend_oku"])["remit"]-v["remit_oku"])
assert float_gap>.2
print(f"H9 rounded input: exact gap {decimal_gap}; float gap {float_gap:.16f}; threshold 0.2 unchanged")
print("PASS cash cap, appropriation lag, loss carry, mutual set-off, forbidden duplicate, reserve credit artificial only")
