from types import SimpleNamespace
import os
from fin_sector import get, forbid_diversion
from NativeSector import opening_book, close_book, coupon_allocation
from NativePension import start, opening_budget, quote, finalize
from ins_pension import FlowRegister, year_liquidity, Session, sell_holding, is_cash

l=SimpleNamespace(A={"FIN":{"BOND":1300.,"LOAN":1000.},"HH":{"DEP":200.}},
                  L={"FIN":{"DEP":1500.,"FUND":580.},"GOV":{"BOND":1320.}})
start_book=opening_book(l)
start(start_book)
alloc=coupon_allocation(start_book,1300.,[(2027,"GOV","FIN","gg_interest_paid",65.,65.)])
close=close_book(start_book,l,alloc)
os.environ["SPE_INS_PENSION"]="P2"
budget=opening_budget(close,60.,600.,0.)
assert budget["willing"] > 0. and budget["investable"] > 0.
actual=quote({"offer":10.},[2.,2.,1.],budget)
assert 0.<actual<=min(5.,budget["investable"],budget["willing"])
next_book, row, entries=finalize(close,{"ins_actual":actual,"unabsorbed":5.-actual},budget,alloc,2028)
assert abs(sum(v if kind=="A" else -v for s,i,kind,v in entries))<1e-9
assert abs(get(next_book,"INS_PENSION","BOND","A")-get(close,"INS_PENSION","BOND","A")-actual)<1e-8
assert abs(row["custody_close"]-budget["custody_open"]+actual)<1e-8
assert row["policy_income_noncash"]==row["coupon_paid"] and row["benefit_live"]==0.
assert get(next_book,"HH","DEP","A")==get(close,"HH","DEP","A")
assert row["hh_entitlement"]==row["fund_liab"]
later=coupon_allocation(next_book,1300.,[(2028,"GOV","FIN","gg_interest_paid",65.,65.)])
assert later["INS_PENSION"][1] > alloc["INS_PENSION"][1]
os.environ["SPE_INS_PENSION"]="P3"
tight=opening_budget(start_book,60.,600.,1.)
assert tight["investable"]==0.
assert year_liquidity(0.,0.,10.,0.,0.,0.)["unpaid_benefit"]==10.
assert not is_cash("ATTRIBUTED_INCOME") and not is_cash("PENSION_ENTITLEMENT_ADJ")
assert sell_holding(10.,10.,False)==0.
reg=FlowRegister(); reg.register("fee","parallel",2.)
try:
    reg.register("fee","live",2.)
except RuntimeError:
    pass
else:
    raise AssertionError("duplicate registration accepted")
try:
    forbid_diversion("SOCIAL_SECURITY_FUND","GOV")
except PermissionError:
    pass
else:
    raise AssertionError("institutional diversion accepted")
s=Session();s.trial(2028,row);s.discard();assert not s.committed
s.trial(2028,row);assert s.commit()
s.trial(2028,row)
try:
    s.commit()
except RuntimeError:
    pass
else:
    raise AssertionError("duplicate year accepted")
print("PASS noncash entitlement and paired custody; one budget; unmet benefit; duplicate rejection; public fund guard; next-year coupon")
