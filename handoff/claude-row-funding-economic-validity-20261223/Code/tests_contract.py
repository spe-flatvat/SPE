"""Hand vectors fixed BEFORE first run of contract.py. usage: python3 -I -B tests_contract.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contract as K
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
# household_bid: deposit 100, fixed outlays 70, floor 10, wish 15 -> room 20 -> bid 15 ; wish 30 -> 20 ; room negative -> 0
t("h1", K.household_bid(100.0, 70.0, 10.0, 15.0), 15.0); t("h2", K.household_bid(100.0, 70.0, 10.0, 30.0), 20.0); t("h3", K.household_bid(100.0, 95.0, 10.0, 15.0), 0.0)
t("h4 none", K.household_bid(None, 70.0, 10.0, 15.0), None); t("h5 zero wish", K.household_bid(100.0, 0.0, 0.0, 0.0), 0.0); raises("h6 negative wish", lambda: K.household_bid(100.0, 0.0, 0.0, -1.0))
# reserve / release
t("r1", K.reserve(50.0, 15.0), (15.0, 35.0)); t("r2 capped", K.reserve(10.0, 15.0), (10.0, 0.0)); raises("r3 negative", lambda: K.reserve(-1.0, 1.0))
t("rl1", K.release(15.0, 15.0), 0.0); t("rl2", K.release(15.0, 4.0), 11.0); raises("rl3 used>reserved", lambda: K.release(15.0, 16.0)); raises("rl4 negative used", lambda: K.release(15.0, -1.0))
# settle by priority: pool 100; dues coupon 30, redemption 50, old 60
d = {"coupon": 30.0, "redemption": 50.0, "old": 60.0}
s = K.settle_priority(100.0, d, ["coupon", "redemption", "old"]); t("p1", (s["paid"]["coupon"], s["paid"]["redemption"], s["paid"]["old"], s["unused"]), (30.0, 50.0, 20.0, 0.0)); t("p1 arrears", s["arrears"]["old"], 40.0)
s = K.settle_priority(100.0, d, ["old", "coupon", "redemption"]); t("p2", (s["paid"]["old"], s["paid"]["coupon"], s["paid"]["redemption"]), (60.0, 30.0, 10.0)); t("p2 arrears", (s["arrears"]["coupon"], s["arrears"]["redemption"]), (0.0, 40.0))
s = K.settle_priority(500.0, d, ["coupon", "redemption", "old"]); t("p3 unused", s["unused"], 360.0); t("p3 no arrears", sum(s["arrears"].values()), 0.0)
s = K.settle_priority(0.0, d, ["coupon", "redemption", "old"]); t("p4 all arrears", s["arrears"], d)
raises("p5 missing order", lambda: K.settle_priority(10.0, d, ["coupon"])); raises("p6 negative pool", lambda: K.settle_priority(-1.0, d, ["coupon", "redemption", "old"]))
# pro rata: pool 70 over dues 30/50/60 (140) -> half each
s = K.settle_pro_rata(70.0, d); t("q1", (s["paid"]["coupon"], s["paid"]["redemption"], s["paid"]["old"]), (15.0, 25.0, 30.0)); t("q2 conserve", sum(s["paid"].values()) + s["unused"], 70.0); t("q3 arrears", s["arrears"]["old"], 30.0)
s = K.settle_pro_rata(200.0, d); t("q4 all paid", (s["unused"], sum(s["arrears"].values())), (60.0, 0.0))
# same pool, different order: total paid equal (conservation), distribution differs
a = K.settle_priority(70.0, d, ["coupon", "redemption", "old"]); b = K.settle_priority(70.0, d, ["old", "coupon", "redemption"])
t("c1 total equal", sum(a["paid"].values()), sum(b["paid"].values())); t("c2 distribution differs", a["paid"]["old"] != b["paid"]["old"], True)
# carry: arrears carried to next year and added to new dues
t("k1", K.carry({"coupon": 5.0, "old": 40.0}, {"coupon": 3.0, "redemption": 10.0, "old": 0.0}), {"coupon": 8.0, "old": 40.0, "redemption": 10.0}); raises("k2 negative", lambda: K.carry({"a": -1.0}, {"a": 1.0}))
# cohort roll: open 60 + issue 15 - principal 15 + valuation 0 = 60; arrears principal_overdue separate
t("o1", K.cohort_roll(60.0, 15.0, 15.0, 0.0), 60.0); t("o2", K.cohort_roll(60.0, 15.0, 15.0, -2.0), 58.0); raises("o3 redeem more than held", lambda: K.cohort_roll(10.0, 0.0, 11.0, 0.0))
# in-kind cash effect is zero by construction; cash purchase effect on NFC equals proceeds
t("i1", K.nfc_cash_effect("IN_KIND", 15.0), 0.0); t("i2", K.nfc_cash_effect("CASH", 15.0), 15.0); t("i3", K.nfc_cash_effect("NO_AGREEMENT", 15.0), 0.0); raises("i4 unknown", lambda: K.nfc_cash_effect("X", 1.0))
# idle cash flag: deposit above tolerance while credit is demanded
t("f1", K.idle_cash_with_credit_demand(62.0, 111.0, 1e-6), True); t("f2", K.idle_cash_with_credit_demand(0.0, 111.0, 1e-6), False); t("f3", K.idle_cash_with_credit_demand(62.0, 0.0, 1e-6), False); t("f4 none", K.idle_cash_with_credit_demand(None, 1.0, 1e-6), None)
# usable opening deposit (diagnostic candidate): deposit 62, reserved 5, floor 10 -> 47 ; negative -> 0
t("u1", K.usable_opening_deposit(62.0, 5.0, 10.0), 47.0); t("u2", K.usable_opening_deposit(8.0, 5.0, 10.0), 0.0); t("u3 none", K.usable_opening_deposit(None, 5.0, 10.0), None)
# saturation ratio: loss 57.8 against reference investment loss bound: ratio of mean investment shortfall to mean reference investment
t("s1", K.shortfall_ratio([100.0, 140.0], [140.0, 140.0]), 0.1428571428571429, 1e-12); t("s2 none", K.shortfall_ratio([], []), None); t("s3 floor", K.shortfall_ratio([0.0, 0.0], [140.0, 140.0]), 1.0)
print(f"tests {ok}/{n}"); sys.exit(0 if ok == n else 1)
