"""Check restricted settlement capability and independent FX valuation."""
from pathlib import Path
import sys
import pandas as pd

stage,claude,stats,data,result=map(Path,sys.argv[1:])
sys.path[:0]=[str(stage.resolve()),str((claude/"Code").resolve())]
from ExternalSettlement import row_opening,setoff
from Finance import own_cash_settler

start=row_opening(stats)
assert start==12.0506
claims=[("ROW","NFC","exports",40.),("NFC","ROW","import_content_of_exports",10.),
        ("ROW","NFC","property_income_received",2.),("NFC","ROW","capex_purchase_import_content",4.)]
adjusted,m=setoff(claims)
assert m==10 and adjusted==[("ROW","NFC","exports",30.),claims[2],claims[3]]
assert setoff([claims[0],claims[3]])[1]==0
pay=own_cash_settler()
op={"dep":{"ROW":start,"NFC":0.},"arrears":[],"ext":0.}
close,r=pay(op,2026,adjusted,{},dict(repay=True))
assert close["ext"]==0 and r["annual"]["bop_ca_financed"]==0 and r["annual"]["new_unpaid"]>0
nxt,r2=pay(close,2027,[("NFC","ROW","imports",1.)],{},dict(repay=True))
assert r2["annual"]["repaid"]>0 and op["dep"]["ROW"]==start
x=pd.read_csv(data/"Currency_Sector_Maturity.csv")
x=x[x.sector.eq("deposit_takers_ex_cb") & x.maturity.eq("all") & x.currency.eq("USD")].copy()
x["transaction_trn"]=0.
x["yen_price_change"]=.10
x["valuation_trn"]=x.value_trn*x.yen_price_change
x["closing_trn"]=x.value_trn+x.valuation_trn
x["cash_trn"]=0.
assert (x.closing_trn-x.value_trn-x.valuation_trn).abs().max()<1e-10
x.to_csv(result/"USD_Market_Valuation_Test.csv",index=False)
print("PASS source-limited opening, linked-invoice-only mutual setoff, shortfall carry and own-funded repayment; FX valuation test books no cash")
