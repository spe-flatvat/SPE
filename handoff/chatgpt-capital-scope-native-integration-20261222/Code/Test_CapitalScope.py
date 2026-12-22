"""Exercise the asset boundary and reject double counting in the native hook."""
import os
from types import SimpleNamespace
import CapitalScope as scope

row=dict(HH_housing_inv=20,I_firm=70,I_gg=30,I_npish=10,F_fin_repl=40)
invoice=dict(item="capex_purchase",invoice_id="2027:HH:NFC:0",payer="HH",
             identified_unfulfilled=2,supply_short=1)
scope.MODE="ON1"
growth=SimpleNamespace(INITIAL_OUTPUT=580,INITIAL_CAPITAL=1646.,DEPRECIATION=.0779)
scope.initialise(growth)
assert growth.INITIAL_CAPITAL==2123.0962743213117
assert growth.DEPRECIATION==.0734790496342681
capital, facts=scope.account(row,[invoice],2,3,60,63.5)
assert capital==63.5 and facts["capital_firm_replacement_real"]==20
assert facts["capital_housing_real"]==8.5 and facts["capital_npish_real"]==5
scope.MODE="ON2"
capital, facts=scope.account(row,[invoice],2,3,60,63.5)
assert capital==55 and facts["capital_replacement_shortfall"]==5
for book, cuts, total in (([invoice,invoice],6,62),([invoice],4,63),([invoice],3,80)):
    try:
        scope.account(row,book,2,cuts,60,total)
    except ValueError:
        continue
    raise AssertionError("Accepted duplicate or unbalanced capital components")
print("PASS exact stock calibration, scope components, NPISH retention, duplicate and mismatch rejection")
