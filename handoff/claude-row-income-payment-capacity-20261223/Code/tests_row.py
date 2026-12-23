"""Hand vectors fixed BEFORE first run. usage: python3 -I -B tests_row.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extacct as X, rowfund as R
n = ok = 0
def t(name, got, exp, tol=1e-12):
    global n, ok; n += 1
    good = (got == exp) if (exp is None or isinstance(exp, (bool, str, dict, tuple, list))) else (got is not None and abs(got - exp) <= tol)
    if good: ok += 1
    else: print("FAIL", name, got, exp)
def raises(name, fn):
    global n, ok; n += 1
    try: fn()
    except ValueError: ok += 1; return
    except Exception as e: print("FAIL wrong exc", name, repr(e)); return
    print("FAIL no raise", name)
# form_request / form_bid
t("q1", R.form_request({}, 50.0, 30.0, 0.03)["qty"], 30.0); t("q2", R.form_request({}, 10.0, 30.0, 0.03)["qty"], 10.0); t("q3", R.form_request({}, -5.0, 30.0, 0.03)["qty"], 0.0)
t("q4 none need", R.form_request({}, None, 30.0, 0.03), None); t("q5 none rate", R.form_request({}, 5.0, 30.0, None), None)
t("b1", R.form_bid(20.0, 15.0, 0.02)["qty"], 15.0); t("b2", R.form_bid(8.0, 15.0, 0.02)["qty"], 8.0); t("b3 zero funds", R.form_bid(0.0, 15.0, 0.02)["qty"], 0.0); t("b4 none", R.form_bid(None, 15.0, 0.02), None)
# match
rq = R.form_request({}, 30.0, 30.0, 0.03); bd = R.form_bid(20.0, 15.0, 0.02)
t("m1", R.match(rq, bd), (15.0, "EXECUTED"))
t("m2 price", R.match(R.form_request({}, 30.0, 30.0, 0.015), bd), (0.0, "PRICE_NOT_AGREED"))
t("m3 equal rate", R.match(R.form_request({}, 30.0, 30.0, 0.02), bd), (15.0, "EXECUTED"))
t("m4 currency", R.match(R.form_request({}, 30.0, 30.0, 0.03, currency="USD"), bd), (0.0, "CURRENCY_MISMATCH"))
t("m5 maturity", R.match(R.form_request({}, 30.0, 30.0, 0.03, maturity=3), bd), (0.0, "MATURITY_MISMATCH"))
t("m6 none", R.match(None, bd), (0.0, "UNIDENTIFIED")); t("m7 no qty", R.match(R.form_request({}, 0.0, 30.0, 0.03), bd), (0.0, "NO_QUANTITY")); t("m8 small request", R.match(R.form_request({}, 4.0, 30.0, 0.03), bd), (4.0, "EXECUTED"))
# issuance
b = X.Books(); b.open("BUYER", "A", "deposit_JPY", 20.0); b.open("ROW", "A", "deposit_JPY", 0.0)
R.issue_bond(b, "i1", "ROW", "BUYER", 15.0)
t("i1", b.bal("BUYER", "A", "deposit_JPY"), 5.0); t("i2", b.bal("BUYER", "A", "bond_JPY"), 15.0); t("i3", b.bal("ROW", "A", "deposit_JPY"), 15.0); t("i4", b.bal("ROW", "L", "bond_JPY"), 15.0)
t("i5 buyer nw", b.networth("BUYER"), 20.0); t("i6 row nw", b.networth("ROW"), 0.0)
raises("i7 unfunded", lambda: R.issue_bond(b, "i2", "ROW", "BUYER", 6.0)); raises("i8 dup id", lambda: R.issue_bond(b, "i1", "ROW", "BUYER", 1.0)); t("i9 unchanged", b.bal("BUYER", "A", "deposit_JPY"), 5.0)
# in-kind exchange does not change cash
c = X.Books(); c.open("NFC", "A", "claim_export", 40.0); c.open("NFC", "A", "deposit_JPY", 7.0); c.open("ROW", "L", "claim_export", 40.0)
R.exchange_in_kind(c, "e1", "NFC", "ROW", "claim_export", 25.0)
t("e1 cash same", c.bal("NFC", "A", "deposit_JPY"), 7.0); t("e2 claim", c.bal("NFC", "A", "claim_export"), 15.0); t("e3 bond", c.bal("NFC", "A", "bond_JPY"), 25.0); t("e4 row payable", c.bal("ROW", "L", "claim_export"), 15.0); t("e5 row bond", c.bal("ROW", "L", "bond_JPY"), 25.0)
raises("e6 more than claim", lambda: R.exchange_in_kind(c, "e2", "NFC", "ROW", "claim_export", 16.0))
# settlement with proceeds: ROW uses 15 raised to pay NFC
d = X.Books(); d.open("NFC", "A", "claim_export", 40.0); d.open("NFC", "A", "deposit_JPY", 7.0); d.open("ROW", "L", "claim_export", 40.0); d.open("ROW", "A", "deposit_JPY", 15.0)
R.settle_claim(d, "s1", "ROW", "NFC", "claim_export", 15.0)
t("s1 nfc cash", d.bal("NFC", "A", "deposit_JPY"), 22.0); t("s2 nfc claim", d.bal("NFC", "A", "claim_export"), 25.0); t("s3 row dep", d.bal("ROW", "A", "deposit_JPY"), 0.0); t("s4 row payable", d.bal("ROW", "L", "claim_export"), 25.0)
raises("s5 ROW lacks cash", lambda: R.settle_claim(d, "s2", "ROW", "NFC", "claim_export", 1.0)); t("s6 no double use of funds", d.bal("ROW", "A", "deposit_JPY"), 0.0)
# waterfall
w = R.service_waterfall(100.0, 30.0, 50.0); t("w1", (w["coupon_paid"], w["redemption_paid"], w["remainder"], w["coupon_overdue"], w["redemption_overdue"]), (30.0, 50.0, 20.0, 0.0, 0.0))
w = R.service_waterfall(40.0, 30.0, 50.0); t("w2", (w["coupon_paid"], w["redemption_paid"], w["remainder"], w["redemption_overdue"]), (30.0, 10.0, 0.0, 40.0))
w = R.service_waterfall(20.0, 30.0, 50.0); t("w3", (w["coupon_paid"], w["coupon_overdue"], w["redemption_paid"], w["redemption_overdue"]), (20.0, 10.0, 0.0, 50.0))
w = R.service_waterfall(0.0, 30.0, 50.0); t("w4 zero pool keeps overdue", (w["coupon_overdue"], w["redemption_overdue"]), (30.0, 50.0)); t("w5 negative", R.service_waterfall(-1.0, 1.0, 1.0), None); t("w6 none", R.service_waterfall(None, 1.0, 1.0), None)
w = R.service_waterfall(100.0, 30.0, 50.0); t("w7 conservation", w["coupon_paid"] + w["redemption_paid"] + w["remainder"], 100.0)
t("cp1", R.coupon_due(200.0, 0.03), 6.0); t("cp2 none", R.coupon_due(None, 0.03), None); t("cp3 negative", R.coupon_due(-1.0, 0.03), None); t("cp4 zero", R.coupon_due(0.0, 0.03), 0.0)
# fx swap
bal = {("A", "JPY"): 150.0, ("B", "USD"): 1.0}
s = R.fx_swap(bal, "A", "B", "JPY", 150.0, "USD", 1.0)
t("f1", (s[("A", "JPY")], s[("A", "USD")], s[("B", "JPY")], s[("B", "USD")]), (0.0, 1.0, 150.0, 0.0)); t("f2 input untouched", bal[("A", "JPY")], 150.0)
t("f3 per currency conserved", R.currency_totals(s), {"JPY": 150.0, "USD": 1.0}); t("f3b before", R.currency_totals(bal), {"JPY": 150.0, "USD": 1.0})
raises("f4 insufficient", lambda: R.fx_swap(bal, "A", "B", "JPY", 151.0, "USD", 1.0)); raises("f5 counter lacks USD", lambda: R.fx_swap(bal, "A", "B", "JPY", 150.0, "USD", 2.0)); raises("f6 same currency", lambda: R.fx_swap(bal, "A", "B", "JPY", 1.0, "JPY", 1.0)); raises("f7 zero leg", lambda: R.fx_swap(bal, "A", "B", "JPY", 1.0, "USD", 0.0))
# valuation separate
v = X.Books(); v.open("BUYER", "A", "bond_JPY", 15.0); v.open("BUYER", "A", "deposit_JPY", 5.0)
R.revalue_bond(v, "v1", "BUYER", -1.5); t("v1", v.bal("BUYER", "A", "bond_JPY"), 13.5); t("v2 cash same", v.bal("BUYER", "A", "deposit_JPY"), 5.0); t("v3 val sum", v.val["BUYER"], -1.5); raises("v4 dup", lambda: R.revalue_bond(v, "v1", "BUYER", 1.0))
# opening/closing roll of a bond tranche: open 100 + issue 20 - redeem 30 + valuation(-2) + other 0 = 88
t("r1", X.stock_flow_roll(100.0, 20.0 - 30.0, -2.0, 0.0), 88.0)
# redemption (vectors fixed before first run of redeem_bond)
rb = X.Books(); rb.open("BUYER", "A", "bond_JPY", 15.0); rb.open("ROW", "L", "bond_JPY", 15.0); rb.open("ROW", "A", "deposit_JPY", 10.0)
R.redeem_bond(rb, "rd1", "ROW", "BUYER", 10.0)
t("rd1", rb.bal("BUYER", "A", "bond_JPY"), 5.0); t("rd2", rb.bal("BUYER", "A", "deposit_JPY"), 10.0); t("rd3", rb.bal("ROW", "A", "deposit_JPY"), 0.0); t("rd4", rb.bal("ROW", "L", "bond_JPY"), 5.0)
raises("rd5 no cash", lambda: R.redeem_bond(rb, "rd2", "ROW", "BUYER", 5.0)); raises("rd6 more than face", lambda: R.redeem_bond(rb, "rd3", "ROW", "BUYER", 6.0)); t("rd7 failed leave", rb.bal("BUYER", "A", "bond_JPY"), 5.0)
print(f"tests {ok}/{n}"); sys.exit(0 if ok == n else 1)
