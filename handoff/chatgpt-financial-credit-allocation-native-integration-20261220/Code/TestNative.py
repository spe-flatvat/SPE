"""Adapter-level finite-capacity and diagnostics/cash boundary checks."""
from NativeChoice import portfolio

pars = dict(k_min=.0371,liq_min=.15,leak=.05,maturity=5)
request = dict(demand_hh=20.,demand_nfc=20.,external_demand=30.,external_actual=0.,
               government_purchase=9.,sold_actual=0.,bond_coupon=.00698,hh_headroom=100.,
               sale_limit=2.,choice_mode="C2")
caps = {"HH":20., "NFC":20.}
approval, rows, meta = portfolio(request,pars,100.,10.,1.,caps)
assert approval["ROW"] == 0. and sum(approval.values()) <= 5. + 1e-10
assert meta["sale_target"] == 2.
assert rows[-1]["approved"] == 9. and rows[-1]["liq_used"] == 0.
assert meta["gov_capacity_reabsorbed"] > 0.
wider = portfolio(dict(request,choice_mode="C4",sale_limit=9999.),pars,100.,10.,1.,caps)[2]
assert 2. < wider["sale_target"] <= 5.
already = portfolio(dict(request,external_actual=4.),pars,104.,10.,.2,caps)[0]
assert max(abs(already[k]-approval[k]) for k in approval) < 1e-10
empty = portfolio(request,pars,100.,.01,0.,caps)[0]
assert sum(empty.values()) == 0.
order = portfolio(dict(request,choice_mode="C1",demand_nfc=1.,demand_hh=1.),pars,100.,10.,1.,caps)[0]
assert order["ROW"] > 0. and order["NFC"] == 1.
declined = next(x for x in rows if x["id"]=="ROW")
assert declined["recovery_status"] == "UNKNOWN_RECOVERY" and declined["exp_loss"] == 0.
print("PASS shared capacity; refusal and unknown recovery; finite sale; restored purchase basis; constrained capital; mandatory absorption")
