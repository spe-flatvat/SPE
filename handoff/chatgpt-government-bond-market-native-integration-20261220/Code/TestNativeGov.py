from NativeGov import cap_issue, clear, household_wish, tagged_gap
from NativeChoice import portfolio
from gov_bond_market import Session, balanced

step=dict(balance=-50.,net_redemption=0.,asset_drawdown=0.,net_issuance=40.,frame_cap_nominal=40.,
          net_financing=40.,debt_close=240.,net_debt=220.,unallocated_cash=-10.)
plan=cap_issue(step,15.,5.,150.)
assert plan["offer"]==40. and plan["above_frame"]==10. and step["debt_close"]==220.
assert step["unallocated_cash"]==-30. and step["frame_cap_nominal"]==40.
fin,hh,trace,entries=clear(plan,15.,5.,150.)
assert (fin,hh)==(15.,5.)
assert trace["unraised"]==30. and trace["bank_deposit_creation"]==15.
assert trace["hh_deposit_transfer"]==5. and trace["reserves_added"]==0.
assert balanced(entries)
assert household_wish("G2",150.,50.)==5. and not household_wish("G1",150.,50.)
# GOV, domestic and ROW must never use the same capacity.
p=dict(k_min=.04,liq_min=.15,leak=.05,maturity=5)
x=dict(choice_mode="C2",external_actual=0.,sold_actual=0.,demand_hh=0.,demand_nfc=4.,external_demand=15.,
       government_purchase=0.,government_voluntary=40.,bond_coupon=.00698,hh_headroom=100.,sale_limit=10.)
approved,_,meta=portfolio(x,p,100.,10.,1.4,{"HH":20.,"NFC":20.})
assert abs(approved["GOV"]-3.)<1e-9 and approved["ROW"]==0.
assert abs(meta["liquidity_after"])<1e-9
before={"ledger":[(2027,"GOV","NFC","supplies",10.,6.)]}
after={"ledger":[(2027,"GOV","NFC","supplies",10.,10.)]}
assert tagged_gap(before,after)==[("NFC","supplies",6.,10.,4.)]
s=Session()
s.trial(2027,plan);s.discard()
assert not s.committed
s.trial(2027,plan);assert s.commit()
s.trial(2027,plan)
try:
    s.commit()
except RuntimeError:
    pass
else:
    raise AssertionError("duplicate market commit")
print("PASS: matched entries; same pool; finite HH; unabsorbed and frame gap; payment trace; discard and duplicate commit")
