"""Independent arithmetic for aspects added at the integration boundary."""
from FINDividends import CURRENT, KEY, apply_limit, restore
from fin_credit import Session, initial_state, step

TOL = 1e-9
state = initial_state(100.,20.,100.,0.,0.,0.)
params = dict(k_min=.05, liq_min=.15, leak=.05)
x = dict(d_loans_hh_exist=0., d_loans_nfc_exist=0., d_bonds_exist=0.,
         d_deposits_exist=0., cash_net_fin=0., retention_fin=0., div_declared_fin=0.,
         demand_hh=0., demand_nfc=50., hh_income=100., nfc_base=100.,
         hh_funds=0., nfc_funds=0.)
session = Session(params,state)
approval = session.trial(2027,x)
assert abs(approval["approved_nfc"] - 25.) <= TOL
session.discard()
assert session.s == state
execution = session.trial(2027,dict(x,demand_nfc=18.))
assert execution["approved_nfc"] == execution["deposits_created"] == 18.
session.commit()
try:
    session.trial(2027,x)
except RuntimeError:
    pass
else:
    raise AssertionError("duplicate accepted")
repayment, _ = step(dict(x,nfc_funds=100.,demand_nfc=0.),params,session.s)
assert abs(repayment["deposits_destroyed"] - 3.6) <= TOL
assert abs(repayment["loans_nfc_close"] - 14.4) <= TOL
arrears, kept = step(dict(x,demand_nfc=0.),params,session.s)
assert abs(arrears["arrears_close"] - 3.6) <= TOL and abs(arrears["provision"] - 1.8) <= TOL
assert kept["inc_nfc"] == 18.
capped, _ = step(x,dict(params,k_min=.99),dict(state,equity=5.))
assert capped["approved_total"] == 0 and capped["binding"]=="capital"
liquidity, _ = step(x,params,dict(state,reserves=14.))
assert liquidity["approved_total"] == 0 and liquidity["binding"]=="liquidity"
assert step(x,dict(params,existing_credit_frame_on=True),state)[0]["approved_total"] == 0

old = dict(year=2027,payer="FIN",payee="CLR",item=KEY,amount=10.,out=10.)
opening, offered, controls = apply_limit(dict(arrears=[old]),[("FIN","CLR",KEY,10.)],2028,13.)
assert opening["arrears"] == [] and [a for _,_,_,a in offered] == [10.,3.]
# The settlement has paid 8 of 10 past due and 2 of 3 offered current.
closing = dict(arrears=[])
result = dict(annual=dict(claims_total=13.,new_unpaid=3.,repaid=0.,cash_out_FIN=10.,cash_in_CLR=10.),
              ledger=[(2028,*offered[0],8.),(2028,"FIN","CLR",CURRENT,3.,2.)],
              repayments=[],unpaid_lines=[])
restore(closing,result,controls,2028)
assert result["ledger"] == [(2028,"FIN","CLR",KEY,10.,2.)]
assert result["repayments"] == [(2028,"FIN","CLR",KEY,2027,8.)]
assert [row["out"] for row in closing["arrears"]] == [2.,8.]
assert result["annual"]["new_unpaid"] == 8. and result["annual"]["payables_close"] == 10.
print("PASS approval/execution split, discarded trial, duplicate refusal, loan/deposit movement, repayment, arrears/loss, capital/liquidity/legacy limit, bilateral dividend deferral and FIFO")
