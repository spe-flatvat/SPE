"""Artificial stock, yield and profit tests with downstream settlement."""
from pathlib import Path
import sys

stage,claude,stats=map(Path,sys.argv[1:])
sys.path[:0]=[str(stage.resolve()),str((claude/"Code").resolve())]
from AssetIncome import payout,match_government_coupon,domestic_bonds
from Finance import own_cash_settler
stock, rd, rr, profit = 100., .04, .02, 20.
base=payout(stock,rd,rr,profit)
more_stock=payout(stock*2,rd,rr,profit)
more_yield=payout(stock,rd*2,rr,profit)
low_profit=payout(stock,rd,rr,3.)
assert all(abs(x-y)<1e-12 for actual,expected in zip((base,more_stock,more_yield,low_profit),((4.,2.),(8.,4.),(8.,2.),(2.,1.))) for x,y in zip(actual,expected))
settle=own_cash_settler()
opening=dict(dep={"ROW":3.,"CLR":0.},arrears=[],ext=0.)
for div, retained in (base,more_stock,more_yield,low_profit):
    _,r=settle(opening,2027,[("ROW","CLR","dividend",div),("ROW","CLR","reinvestment",retained)],{},
               dict(repay=True,noncash=True),noncash_items=("reinvestment",))
    assert abs(r["annual"]["new_unpaid"]-max(0.,div-3))<1e-10
    assert r["noncash"][0][4]==retained
    assert abs(payout(stock+retained,rd,rr,None)[0]-(stock+retained)*rd)<1e-12
cla=[("GOV","FIN","gg_interest_paid",10.),("FIN","CLR","property_income_paid",4.),
     ("CLR","HH","property_income_received",4.)]
changes,rows=match_government_coupon(cla,{"HH":30.},100.)
assert ("GOV","HH","gg_interest_direct_holder",3.) in changes
assert ("GOV","FIN","gg_interest_paid",7.) in changes
assert sum(v for p,q,k,v in changes if p=="GOV")==10
assert domestic_bonds(stats)=={"HH":20.0373,"NFC":9.0974}
print("PASS independent stock, yield and profit shifts, cash cap and noncash retained rollover; public coupon conservation")
