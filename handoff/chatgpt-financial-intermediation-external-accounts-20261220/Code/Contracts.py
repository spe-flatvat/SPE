"""Test interest allocation/means, matched cash and external repayment."""
from collections import defaultdict
from pathlib import Path
import sys

stage, claude = map(Path,sys.argv[1:])
sys.path[:0]=[str(stage.resolve()),str((claude/"Code").resolve())]
from Finance import match_property, own_cash_settler

class Ledger:
    _open = {(sector,instrument):(10.,10.) for sector in ("HH","NFC") for instrument in ("DEP","LOAN")}
    def __init__(self):
        self.claims=[]
    def pay(self,payer,payee,item,value):
        self.claims.append((payer,payee,item,value))

ledger=Ledger()
envelope={k:(3.,4.) for k in ("HH","NFC","FIN")}
matched=match_property(ledger,envelope,600,600,{k:(2.,2.) for k in envelope},.1,.1)
assert all(r[-1]==1 for r in matched)
cash_net=defaultdict(float)
for p,q,_,a in ledger.claims:
    cash_net[p]-=a
    cash_net[q]+=a
assert all(cash_net[k]==r-p for k,(r,p) in envelope.items())
assert cash_net["CLR"]==3.
settle=own_cash_settler()
start=dict(dep={"ROW":1.,"NFC":0.},arrears=[],ext=0.,reserve={})
close,res=settle(start,2027,[("ROW","NFC","exports",10.)],{},dict(repay=True))
assert close["dep"]["NFC"]==1 and res["annual"]["new_unpaid"]==9 and close["ext"]==0
assert start["dep"]["ROW"]==1 and not start["arrears"]
nxt,result=settle(close,2028,[("NFC","ROW","imports",1.)],{},dict(repay=True))
assert result["annual"]["repaid"]==1. and nxt["arrears"][0]["out"]==8.
assert nxt["dep"]["ROW"]==0. and nxt["ext"]==0
print("PASS matched interest preserves net accrual; cash-limited ROW creates arrears; later payment uses its own cash; prior state intact")
