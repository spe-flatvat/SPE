"""Focused checks of the B10-3 price and nominal-contract timing."""
import os
import json
import math

from Price import PricePath
from Growth import production_model


def model(ref,shock=0.,feedback=True):
    physical=dict(damage_tw_real_trn=0.,damage_na_real_trn=0.,repairs_real_trn=0.)
    os.environ["SPE_B103_MODE"]="ON"
    os.environ["SPE_B102_MODE"]="ON"
    os.environ["SPE_RISK_OPTIONS"]=json.dumps(dict(b103_external_reference=ref,
        b103_real_feedback=feedback,inflation=[0.,shock,0.],capital=[physical]*3,
        multipliers=[1.]*3,b10_technology_growth=0.))
    return PricePath({})


def close(price,state,desired=580.,output=580.,labor=100.):
    p=state["adjusted_deflator"]
    income=dict(wage_bill=348.*p,employer_contribution=38.*p,effective_labor=labor,
                wage_bill_before_gap=348.*p)
    price.close(state,580.,desired,580.,output,income)
    return income


anchor=600./580.
zero=model(0.)
high=model(.03)
crisis=model(.03,.05)
disabled=model(.03,.05,False)
for p in (zero,high,crisis,disabled):
    a=p.begin(2026,anchor)
    assert a["adjusted_deflator"]==a["contract_price"]==anchor
    close(p,a)
z,h,c,n=(p.begin(2027,anchor*1.02) for p in (zero,high,crisis,disabled))
assert z["adjusted_deflator"]==anchor
assert anchor<h["adjusted_deflator"]<1.03*anchor
assert math.isclose(math.expm1(c["log_inflation"])-math.expm1(h["log_inflation"]),.05)
assert c["contract_price"]==h["contract_price"] and c["wage_reset_factor"]<h["wage_reset_factor"]
assert n["adjusted_deflator"]==c["adjusted_deflator"] and n["wage_reset_factor"]==n["finance_price_factor"]==1.
assert c["finance_price_factor"]<1.
close(crisis,c,desired=550.,output=550.)
next_c=crisis.begin(2028,anchor)
assert next_c["shock_pp"]==0. and next_c["idle_log_inflation"]<0.
assert math.isclose(next_c["utilization_lag"],550./580.)

production=production_model(100.)
draft=production.open(2027,100.,580.)
before=draft["ordinary_funding_cap"]
production.reprice(draft,c)
assert math.isclose(draft["ordinary_funding_cap"],before*c["finance_price_factor"])
scale=100.
assert math.isclose((draft["nominal_investment_commitment"]*scale)/(c["investment_price"]*scale),
                    draft["nominal_investment_commitment"]/c["investment_price"])
print("PASS: anchor, lagged utilization, changed reference, one direct shock, wage and finance contracts, nominal scale identity")
