"""Synthetic check of two directions, cash shortage and paired noncash equity."""
from pathlib import Path
import sys
stage,claude,data=map(Path,sys.argv[1:])
sys.path[:0]=[str(stage.resolve()),str((claude/"Code").resolve())]
from PrimaryIncome import REINVEST, allocation, equity_pair, split_property
from Finance import own_cash_settler

old={"dep":{"ROW":4.,"CLR":1.},"arrears":[],"ext":0.}
weights=allocation(data/"BOP_Primary_FY.csv")
gross=[("ROW","CLR","property_income_from_abroad",10.),("CLR","ROW","property_income_to_abroad",3.)]
claims=split_property(gross,weights)
assert abs(sum(a for p,q,i,a in claims if p=="ROW")-10.)<1e-12
assert abs(sum(a for p,q,i,a in claims if q=="ROW")-3.)<1e-12
settlement=own_cash_settler()
new,res=settlement(old,2026,claims,{},dict(repay=True,noncash=True),noncash_items=(REINVEST,))
eq=equity_pair(res["noncash"],2026,old)
assert eq[3]>eq[4]>0 and eq[1]==eq[2]==0
assert not any(r[3]==REINVEST for r in res["ledger"])
assert any(r["item"].endswith("dividend") for r in new["arrears"])
assert abs(res["annual"]["claims_total"]+eq[3]+eq[4]-13)<1e-12
assert old["dep"]["ROW"]==4 and old["arrears"]==[]
next_eq=equity_pair([],2027,dict(reinvest_assets=eq[-2],reinvest_liabilities=eq[-1]))
assert next_eq[-2:]==eq[-2:]
print("PASS gross two directions, reinvest noncash, paired equity, cash shortage, dividend arrears, pure trial and rollover")
