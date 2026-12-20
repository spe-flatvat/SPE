from types import SimpleNamespace
from fin_sector import (get, new_book, set_, tax_payment, government_payment, currency_withdrawal,
                        interbank_transfer, boj_buy_existing, boj_buy_primary, total)
from NativeSector import opening_book, coupon_allocation, close_book, opening_budgets
from NativeGov import cap_issue, clear

ledger=SimpleNamespace(A={"FIN":{"BOND":1300.,"LOAN":1000.},"HH":{"DEP":200.}},
                       L={"FIN":{"DEP":1500.,"FUND":580.},"GOV":{"BOND":1320.}})
b=opening_book(ledger)
coupon=coupon_allocation(b,1300.,[(2027,"GOV","FIN","gg_interest_paid",10.,8.)])
c=close_book(b,ledger,coupon)
assert sum(x[1] for x in coupon.values())==get(c,"BANK","COUPON_CUSTODY","L")
assert total(c,"RESERVES","A")==total(b,"RESERVES","A")
for i in ("BOND","LOAN","DEP","FUND"):
    assert abs(total(c,i,"A")-total(b,i,"A"))<1e-8
hh,nfc=opening_budgets({"dep":{"HH":200.,"NFC":100.}},100.,97.,600.)
assert (hh,nfc)==(5.,1.91)
step=dict(balance=-12.,net_redemption=0.,asset_drawdown=0.,frame_cap_nominal=10.,
          net_issuance=10.,net_financing=10.,debt_close=100.,net_debt=100.,unallocated_cash=-2.)
p=cap_issue(step,4.,hh,200.,nfc,100.)
assert abs(p["nfc_actual"]-1.91)<1e-8 and step["net_issuance"]==10.
_,_,_,t,entries=clear(p,4.,5.,200.,1.91,100.)
assert abs(t["bank_deposit_creation"]-3.09)<1e-8 and t["reserves_added"]==0.
assert any(row[:3]==("NFC","DEP","A") and row[3]==-1.91 for row in entries)

base=new_book()
for sec,inst,side,x in (("HH","DEP","A",20.),("BANK","DEP","L",20.),
                     ("BANK","RESERVES","A",15.),("BOJ","RESERVES","L",15.),
                     ("BANK","BOND","A",8.)):
    set_(base,sec,inst,side,x)
tax=tax_payment(base,"HH","BANK",5.)
assert get(tax,"GOV","GOVDEP","A")==5. and get(tax,"BANK","RESERVES","A")==10.
assert get(government_payment(tax,"HH","BANK",5.),"HH","DEP","A")==20.
inter=interbank_transfer(base,"BANK","BANK2",2.)
assert total(inter,"RESERVES","A")==15. and get(inter,"BANK2","RESERVES","A")==2.
cash=currency_withdrawal(base,"HH","BANK",2.)
assert get(cash,"BOJ","CURRENCY","L")==2. and total(cash,"RESERVES","A")==13.
assert total(boj_buy_existing(base,"BANK",2.,authority=True),"RESERVES","A")==17.
for func,args in ((boj_buy_primary,(base,1.)),(boj_buy_existing,(base,"BANK",1.))):
    try:
        func(*args)
    except PermissionError:
        pass
    else:
        raise AssertionError("unauthorized central-bank operation allowed")
print("PASS balanced classification, restricted settled coupon, finite joint purchase, central-bank tax/spend/transfer/currency/secondary and authorization guards")
