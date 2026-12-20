from copy import deepcopy

from NativeExternal import bank_quote, settle


def test_trial(mode):
    opening=dict(dep={"HH":100.,"NFC":0.,"ROW":0.},
                 external_assignments=[dict(origin=2026,item="exports",owner="FIN",balance=5.)])
    closing=dict(dep={"HH":60.,"NFC":20.,"ROW":0.},
                 arrears=[dict(payer="ROW",payee="NFC",year=2027,item="exports",out=45.)])
    result=dict(repayments=[(2027,"ROW","NFC","exports",2026,5.)],annual={})
    snapshot=deepcopy(opening)
    settle(mode,2027,opening,closing,result,600.,dict(bank_room=12.,floor=50.,hh_draw=0.))
    assert opening==snapshot
    assert result["repayments"]==[(2027,"ROW","FIN","assigned_external_principal",2026,5.)]
    ext=result["external_positions"]
    assert ext["bank_recovered"]==5.
    assert ext["investor_acquired"]==(0. if mode=="E2" else 10.)
    assert ext["bank_acquired"]==(0. if mode=="E1" else 12.)
    assert ext["investor_acquired"]+ext["bank_acquired"]<=29.684
    assert closing["dep"]["HH"]>=50. and closing["dep"]["ROW"]==0.
    assert closing["dep"]["NFC"]==15.+ext["investor_acquired"]+ext["bank_acquired"]
    assert closing["arrears"][0]["out"]==45.
    assert ext["external_cash_created"]==0.
    return ext


for m in ("E1","E2","E3"):
    test_trial(m)
params=dict(k_min=.1,liq_min=.1,leak=.05)
credit=dict(executed_total=10.,equity_open=10.,provision=0.,assets_close=98.,
            reserves_close=13.,deposits_close=100.)
ext=dict(bank_acquired=0.,bank_open=0.,bank_recovered=0.)
assert abs(bank_quote("E3",600.,credit,params,ext)-1.5)<1e-9
credit["assets_close"]+=2.
assert bank_quote("E3",600.,credit,params,ext)==0.
print("PASS three assignments, investor floor, shared cap, actual holder recovery, unchanged ROW obligation, no reserve creation, domestic loan competes for bank capital")
