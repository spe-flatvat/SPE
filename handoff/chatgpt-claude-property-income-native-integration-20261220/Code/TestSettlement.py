"""Independent settlement transmission checks using the native components."""
import os

from CashBridge import SHARES, OPTIONS
from Closure import operating_gap
from Finance import own_cash_settler
from NativeProperty import form_claims
from PrimaryIncome import REINVEST

TOL = 1e-9
original = [("CLR", "NFC", "property_income_received", 50.)]
cash, noncash, _, equity, _, _ = form_claims(original, {}, 2027, 100., 90., "JOINT")
assert sum(row[4] for row in equity if row[1] == "NFC") > 0.
routed = sum(a for p,q,k,a in cash if k.endswith("direct_dividend_holder"))
assert routed > 1.
run = own_cash_settler()


def case(deposit, include_noncash):
    state = dict(dep={"ROW": deposit, "NFC": 0., "CLR": 0.}, arrears=[], ext=0., reserve={})
    claims = cash + noncash if include_noncash else cash
    closed, result = run(state, 2027, claims, {}, dict(OPTIONS, row_fin=False), SHARES, (REINVEST,))
    dividend = [x for x in result["ledger"] if x[3].endswith("direct_dividend_holder")]
    assert len(dividend) == 1
    paid = dividend[0][-1]
    arrears = sum(x["out"] for x in closed["arrears"] if x["item"].endswith("direct_dividend_holder"))
    assert abs(paid + arrears - routed) <= TOL
    # Compare with the native availability term using a binding cash budget.
    gap = operating_gap(original, result)["NFC"]
    investable = max(0., 50. + gap)
    assert abs(investable - sum(x[-1] for x in result["ledger"] if x[2] == "NFC")) <= TOL
    return paid, arrears, investable, closed["dep"]


hypo = case(0., True)
funded = case(500., True)
cash_only = case(500., False)
assert funded[0] > hypo[0] and hypo[1] > funded[1] and funded[2] > hypo[2]
assert funded == cash_only
print(f"PASS routed={routed:.8f} no_cash={hypo[:3]} funded={funded[:3]}")
print("PASS noncash removal leaves cash deposits, payment, arrears and investment funding identical")
