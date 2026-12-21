"""Endpoint and neutral-mode checks for the scoped interventions."""
import os
from math import isclose

from NativeTransmissionDiagnostic import Diagnostic
from PersonalTax import profile

os.environ.pop("SPE_TRANSMISSION_CF",None)
neutral = Diagnostic("SQ","COMMON")
assert neutral.formation(2028,120.,1.2)==(100.,1.2)
assert neutral.review(2028,.1,"BASE",None,{})==(.1,"BASE",None,{})
items=dict(wages=300.,interest_received=10.,mixed_income=None)
p=lambda fraction: profile(2032,items,.13,"BOTH",addback=fraction)["target"]
left,right=p(0.),p(1.)
assert isclose(right,profile(2032,items,.13,"COEXIST")["target"])
for fraction in (.25,.50,.75):
    assert isclose(p(fraction),left+fraction*(right-left))
for name, rate in [("CF2_25",.25),("CF2_50",.50),("CF2_75",.75)]:
    os.environ["SPE_TRANSMISSION_CF"]=name
    assert Diagnostic("N3","BOTH").addback==rate
for name in ("CF1","CF3"):
    os.environ["SPE_TRANSMISSION_CF"]=name
    s=Diagnostic("N3","BOTH")
    if name=="CF1":
        realized, price=s.formation(2055,120.,1.2)
        assert isclose(realized*price,120.) and price==s.investment_prices[2055]
    else:
        r,reason,_,state=s.review(2055,.15,"SHADOW",-.2,{})
        assert state["rate"]==r and reason==s.reference_reviews[2055]["n3_reason"]
print("PASS neutral behavior, CF2 interpolation/endpoints, CF1 valuation, CF3 frozen inputs")
