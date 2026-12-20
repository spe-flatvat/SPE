"""Run independent examples through the native enterprise and cash adapters."""
from CashBridge import OPTIONS, SHARES
from Closure import operating_gap
from Enterprise import KEY, accrue
from Finance import own_cash_settler
from PrimaryIncome import REINVEST
from profit_bridge import Session

TOL = 1e-8
settle = own_cash_settler()
options = dict(OPTIONS, row_fin=False)
source = [("NFC", "CLR", "property_income_paid", 20.), ("NFC", "GOV", "corporate_tax", 9.)]
basis = {"NFC": (7., 4., 12.), "FIN": (0., 0., 0.)}
empty = dict(dep={"NFC": 0., "CLR": 0., "GOV": 0.}, arrears=[], ext=0., reserve={})
cash, _, _ = accrue(2027, source, basis, "DIV", (REINVEST,))
holder = sum(v for _, _, k, v in cash if k == KEY)
assert holder < 10. and holder >= 0.
loss = {"NFC": (-7., 4., 12.), "FIN": (0., 0., 0.)}
restricted, profile, _ = accrue(2027, source, loss, "DIV", (REINVEST,))
assert not any(label == KEY and value > TOL for _, _, label, value in restricted)
assert profile[0][2]["entrepreneurial_profit"] < 0.
closed, r = settle(empty, 2027, source, {}, options, SHARES, (REINVEST,))
tax_open = sum(x["out"] for x in closed["arrears"] if x["item"] == "corporate_tax")
assert abs(tax_open-9.) < TOL
state2, paid = settle(closed, 2028, [], {"NFC": 80.}, options, SHARES, (REINVEST,))
assert any(x[3]=="corporate_tax" and x[-1] > 0. for x in paid["repayments"])
assert state2["dep"]["NFC"] < 80.
payout_basis = {"NFC": (21., 4., 12.), "FIN": (0., 0., 0.)}
only_div, _, _ = accrue(2027, source, payout_basis, "DIV", (REINVEST,))
funded = dict(empty,dep=dict(empty["dep"],NFC=50.))
_, before = settle(funded, 2027, source, {}, options, SHARES, (REINVEST,))
_, after = settle(funded, 2027, only_div, {}, options, SHARES, (REINVEST,))
available = lambda result: max(0., 15. + operating_gap(source, result)["NFC"])
assert available(after) > available(before)
with_noncash = only_div + [("ROW", "NFC", REINVEST, 300.)]
new, ncr = settle(funded, 2027, with_noncash, {}, options, SHARES, (REINVEST,))
assert new["dep"] == settle(funded, 2027, only_div, {}, options, SHARES, (REINVEST,))[0]["dep"]
assert ncr["noncash"] and available(ncr) == available(after)

s = Session({})
x = profile[0][1]
s.trial(2027, x)
s.discard()
assert not s.hist
s.trial(2027, x)
s.commit()
try:
    s.trial(2027, x)
except RuntimeError:
    pass
else:
    raise AssertionError("duplicate commit allowed")
print("PASS: loss, distribution cap, actual tax arrears, subsequent settlement, operating cash returned to investment, noncash exclusion, discard and duplicate guard")
