"""Boundary tests with independently solved small ledgers."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import expbank

checks = 0
def equal(got, expected):
    global checks
    assert math.isclose(got, expected, abs_tol=1e-12, rel_tol=0.), (got, expected)
    checks += 1

# 80 screened units compete for 40 available units. The excluded ROW order
# uses neither budget. Check each of the two ways the 40-unit bound can bind.
for cash, capital, left in ((24.,40.,12.),(12.,100.,0.)):
    result=expbank.prorata({"NFC":40.,"GOV":30.,"ROW":20.,"HH":10.},
                          ["NFC","GOV","HH"],cash,.3,capital)
    for key,expected in {"NFC":20.,"GOV":15.,"HH":5.,"ROW":0.}.items():
        equal(result["approved"][key],expected)
    equal(result["liquidity_left"],left)

history=[2.,-1.,5.,11.]
assert expbank.prior_history(history,"MEAN3")==[-1.,5.,11.]
assert history==[2.,-1.,5.,11.]
checks+=2

# 10 of 100 opening units become delinquent, then 4 net units recover.
# The two exposure-years have 100 each. An unobserved future point is ignored.
for year,ars,inc in ((2027,0.,100.),(2028,10.,100.),(2029,6.,0.),(2032,90.,100.)):
    expbank.record_accepted(year,ars,inc,[])
view=expbank.cr_estimate(2030)
equal(view["hazard"],.05)
equal(view["cure_share"],.4)
equal(view["p_cum"],1.-.95**5)
equal(view["el_annual"],.3*(1.-.95**5)/5.)
try:
    expbank.record_accepted(2028,0.,0.,[])
except ValueError:
    checks+=1
else:
    raise AssertionError("Accepted year was recorded twice")
print(f"Independent boundary examples: {checks}/{checks}")
