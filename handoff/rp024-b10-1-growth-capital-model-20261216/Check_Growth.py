"""Check capital timing and limiting conditions independently of native routes."""
import json
import math
import os
from contextlib import contextmanager
from unittest.mock import patch

from Growth import Production


@contextmanager
def scenario(damage=0., repair=0.):
    physical=dict(damage_tw_real_trn=0.,damage_na_real_trn=0.,repairs_real_trn=0.)
    shock=dict(physical,damage_tw_real_trn=damage,repairs_real_trn=repair)
    previous=os.environ.get("SPE_RISK_OPTIONS")
    os.environ["SPE_RISK_OPTIONS"]=json.dumps(dict(
        capital=[physical,shock,physical],multipliers=[1.,1.,1.],b10_technology_growth=0.))
    try:
        yield Production(100.)
    finally:
        if previous is None:
            del os.environ["SPE_RISK_OPTIONS"]
        else:
            os.environ["SPE_RISK_OPTIONS"]=previous


def first(model):
    state=model.open(2026,100.,580.)
    model.close(state,(0.,),580.,580.,{})
    assert state["capacity"]==580. and state["capital_close"]==1740.


with scenario() as zero, scenario() as normal:
    first(zero)
    first(normal)
    a=zero.open(2027,100.,580.)
    b=normal.open(2027,100.,580.)
    assert a["capacity"]==b["capacity"]==580.
    zero.close(a,(-87.,),580.,580.,{})
    normal.close(b,(0.,),580.,580.,{})
    assert a["formation"]==0. and a["capital_close"]==1653.
    assert b["formation"]==87. and b["capital_close"]==1740.
    assert zero.open(2028,100.,580.)["capacity"]<normal.open(2028,100.,580.)["capacity"]

with scenario(damage=20.,repair=10.) as model:
    first(model)
    a=model.open(2027,100.,580.)
    assert a["capacity"]<580.
    model.close(a,(0.,),1000.,500.,{})
    assert a["formation"]==a["investment_unfilled"]==43.5
    assert a["damage"]==20. and a["repair"]==10.
    assert math.isclose(a["capital_close"],1686.5)
with patch("Growth.DEPRECIATION",0.), scenario() as model:
    first(model)
    a=model.open(2027,100.,580.)
    model.close(a,(-87.,),580.,580.,{})
    assert a["depreciation"]==a["formation"]==0. and a["capital_close"]==1740.

print("PASS: fixed anchor, zero investment and depreciation, delivery rationing, damage and repair, next-year transmission")
