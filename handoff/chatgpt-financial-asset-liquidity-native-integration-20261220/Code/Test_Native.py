"""Check finite sale, coupon assignment and preserved reserve under scarcity."""
from collections import defaultdict
from types import SimpleNamespace

from NativeAsset import coupon,sale
from fin_liq import Session,sell_securities

prior={"bonds":100.,"deposits":100.,"reserves":15.}
s=Session(prior)
trial=s.trial(2027,sell_securities,1.,1.)
assert trial["state"]==dict(bonds=99.,deposits=99.,reserves=15.)
s.discard(trial)
assert s.state==prior
s.commit(trial)
try:
    s.commit(trial)
except RuntimeError:
    pass
else:
    raise AssertionError("duplicate sale was committed")

ledger=SimpleNamespace(A={"HH":{"BOND":0.},"FIN":{"BOND":100.}},
    L={"GOV":{"BOND":100.}},_open={("FIN","BOND"):(100.,0.)},_flow=defaultdict(float))
def sync():
    ledger.A["FIN"]["BOND"]=ledger.L["GOV"]["BOND"]-ledger.A["HH"]["BOND"]
ledger.fin_sync=sync
opening={"dep":{"HH":60.,"NFC":40.}}
poor={"dep":{"HH":10.,"NFC":40.}}
cfg=dict(hh_draw=0.,floor=20.,sale_room=99.)
assert sale(ledger,opening,poor,{"annual":{}},cfg,2027)==0.
closing={"dep":{"HH":60.,"NFC":40.}}
row={"annual":{}}
assert sale(ledger,opening,closing,row,cfg,2027)==2.
assert ledger.A["HH"]["BOND"]==2. and ledger.L["GOV"]["BOND"]==100.
assert closing["dep"]["HH"]==58. and row["bond_sale"]["reserve_change"]==0.
items,q=coupon([("GOV","FIN","gg_interest_paid",10.)],2.,100.)
assert abs(q-.2)<1e-9 and sum(x[3] for x in items)==10.
assert items[1][:3]==("GOV","HH","gg_interest_direct_holder")
print("PASS finite sale, cash insufficiency, unchanged issuer claim, reserve unchanged, coupon reallocated, discard, duplicate commit rejection")
