"""Boundary tests of the native adapter and the actual clearing hook."""
from math import isclose

from NativeROW import clear_rows, engine_step
from NativeHousehold import consumption
from PersonalTax import income_sources, profile, settlement, total_base
from n3_tax import Ledger, asset_transfer, inheritance_tax
from tax_policy import n3_review

ledger = [(2027,"NFC","HH","wage",100.,95.),
          (2027,"FIN","HH","direct_deposit_interest",10.,8.),
          (2027,"NFC","HH","gross_os_hh_mixed_and_imputed_rent",50.,50.),
          (2027,"CLR","HH","property_income_received",30.,30.),
          (2027,"HH","GOV","income_tax",15.,12.)]
result = dict(ledger=ledger,repayments=[(2027,"HH","GOV","income_tax",2026,2.)])
items = income_sources(result,dict(owner_os=40.))
assert total_base(items)==110 and items["mixed_income"] is None and items["dividends"] is None
assert settlement(result)==dict(accrued=15.,cash=12.,unpaid=3.,old_cash=2.)
assert profile(2032,items,.1,"COMMON")["target"]==11.
assert profile(2032,items,.1,"BOTH")["target"]==32.
assert profile(2032,items,.1,"HALF")["target"]==21.5
assert profile(2032,items,.1,"COEXIST")["target"]==43.
assert isclose(profile(2027,items,.1,"BOTH")["target"],14.5)
assert profile(2032,{**items,"wages":90.},.1,"BOTH")["target"] < 32.
higher = consumption({}, 100., 0., 0., 0., .8, 0.)[0]
lower = consumption({}, 90., 0., 0., 0., .8, 0.)[0]
assert lower < higher
print("PASS native source exclusion, tax phase, coverage, coexistence and earned-income transmission")
engine_step("PROPORTIONAL") # Compile the hooks against fixed FCE.
paid,_ = clear_rows([("HH","GOV","income_tax",4.),("HH","GOV","old",3.)],
                    {"HH":4.},["HH","GOV"],"PROPORTIONAL",old_map={"old":{}})
assert paid==[1.,3.]
print("PASS native old tax priority and finite current cash")
trial_ledger = Ledger()
discarded = trial_ledger.trial()
discarded.accrue(2027,"WAGE","ledger",30.)
discarded.discard()
trial = trial_ledger.trial()
trial.accrue(2027,"WAGE","ledger",30.)
assert trial.commit(2027)==30.
try:
    trial_ledger.trial().commit(2027)
except ValueError:
    pass
else:
    raise AssertionError("duplicate year")
assert asset_transfer(25.,inheritance_tax(25.))==dict(heirs_net=15.,government=10.,gdp_effect=0.,income_created=0.)
try:
    n3_review({"rate":.10,"queue":[]},2030,{2030:100.},False)
except ValueError:
    pass
else:
    raise AssertionError("simultaneous review data")
print("PASS asset transfer, trial discard/commit and lagged N3 information")
