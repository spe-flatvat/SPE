"""Hand vectors fixed BEFORE first run of hhasset.py. usage: python3 -I -B tests_hh.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hhasset as H
n = ok = 0
def t(name, got, exp, tol=1e-9):
    global n, ok; n += 1
    good = (got == exp) if (exp is None or isinstance(exp, (bool, str, dict, tuple, list))) else (got is not None and abs(got - exp) <= tol)
    if good: ok += 1
    else: print("FAIL", name, got, exp)
def raises(name, fn, exc=ValueError):
    global n, ok; n += 1
    try: fn()
    except exc: ok += 1; return
    except Exception as e: print("FAIL wrong exc", name, repr(e)); return
    print("FAIL no raise", name)
# funds: opening deposit + CONFIRMED income; debt service (contract) first, then living, then liquidity floor; the rest is investable
f = H.household_funds(10.0, 90.0, 60.0, 15.0, 5.0)
t("f1 pool", f["pool"], 100.0); t("f2 debt paid", f["debt_paid"], 15.0); t("f3 living paid", f["living_paid"], 60.0); t("f4 floor kept", f["floor_kept"], 5.0); t("f5 investable", f["investable"], 20.0); t("f6 no shortfall", (f["debt_unpaid"], f["living_unpaid"], f["floor_shortfall"]), (0.0, 0.0, 0.0))
f = H.household_funds(0.0, 50.0, 60.0, 15.0, 5.0); t("f7 debt first", f["debt_paid"], 15.0); t("f8 living short", f["living_paid"], 35.0); t("f9 living unpaid kept", f["living_unpaid"], 25.0); t("f10 no investable", f["investable"], 0.0); t("f11 floor shortfall", f["floor_shortfall"], 5.0)
f = H.household_funds(0.0, 10.0, 60.0, 15.0, 5.0); t("f12 debt partly unpaid", (f["debt_paid"], f["debt_unpaid"]), (10.0, 5.0)); t("f13 living zero", f["living_paid"], 0.0)
f = H.household_funds(0.0, 50.0, 60.0, 15.0, 5.0, order="LIVING_FIRST"); t("f14 living first diag", (f["living_paid"], f["debt_paid"], f["debt_unpaid"]), (50.0, 0.0, 15.0))
f = H.household_funds(-4.0, 10.0, 0.0, 0.0, 0.0); t("f15 negative opening never spendable", f["pool"], 10.0)
f = H.household_funds(3.0, 0.0, 1.0, 1.0, 0.0); t("f16 identity", f["debt_paid"] + f["living_paid"] + f["floor_kept"] + f["investable"], f["pool"])
raises("f17 expected income cannot be passed negative", lambda: H.household_funds(0.0, -1.0, 0.0, 0.0, 0.0)); raises("f18 nan", lambda: H.household_funds(float("nan"), 0.0, 0.0, 0.0, 0.0)); raises("f19 order", lambda: H.household_funds(0.0, 0.0, 0.0, 0.0, 0.0, order="X"))
# asset scores: excess return minus risk penalty, never negative; deposit is the residual
s = H.asset_scores({"EQ": 0.07, "BOND": 0.02, "FOR": 0.06}, {"EQ": 0.1, "BOND": 0.05, "FOR": 0.1}, 0.01, 2.0)
t("a1 eq", s["EQ"], 0.04); t("a2 bond", s["BOND"], 0.005); t("a3 foreign", s["FOR"], 0.03)
s2 = H.asset_scores({"EQ": 0.0}, {"EQ": 0.1}, 0.01, 2.0); t("a4 negative score floored", s2["EQ"], 0.0)
w = H.target_weights({"A": 3.0, "B": 1.0}); t("w1", (w["A"], w["B"]), (0.75, 0.25)); t("w2 all zero scores", H.target_weights({"A": 0.0, "B": 0.0}), {"A": 0.0, "B": 0.0})
raises("w3 negative score", lambda: H.target_weights({"A": -1.0}))
# desired purchases: share of investable, split by weights; observed composition is reference only
d = H.desired_purchases(20.0, {"A": 0.75, "B": 0.25}, 0.5); t("d1", (d["A"], d["B"]), (7.5, 2.5)); t("d2 zero share", H.desired_purchases(20.0, {"A": 1.0}, 0.0), {"A": 0.0}); raises("d3 share range", lambda: H.desired_purchases(20.0, {"A": 1.0}, 1.5)); raises("d4 weights over 1", lambda: H.desired_purchases(20.0, {"A": 0.8, "B": 0.5}, 0.5))
t("d5 reference weights not enforced", H.reference_weights({"DEP": 1000.0, "EQ": 500.0, "BOND": 500.0})["EQ"], 0.25)
# execution: min(desired, supply, approval), then limited by buyer cash; unmet reported separately
e = H.execute({"A": 7.5, "B": 2.5}, {"A": 100.0, "B": 100.0}, {"A": 100.0, "B": 100.0}, 100.0); t("e1 full", (e["executed"]["A"], e["executed"]["B"]), (7.5, 2.5)); t("e2 no unmet", e["unmet_total"], 0.0)
e = H.execute({"A": 7.5, "B": 2.5}, {"A": 3.0, "B": 100.0}, {"A": 100.0, "B": 100.0}, 100.0); t("e3 supply binds", e["executed"]["A"], 3.0); t("e4 unmet", e["unmet"]["A"], 4.5)
e = H.execute({"A": 7.5, "B": 2.5}, {"A": 100.0, "B": 100.0}, {"A": 2.0, "B": 100.0}, 100.0); t("e5 approval binds", e["executed"]["A"], 2.0)
e = H.execute({"A": 7.5, "B": 2.5}, {"A": 100.0, "B": 100.0}, {"A": 100.0, "B": 100.0}, 5.0); t("e6 cash binds pro rata A", e["executed"]["A"], 3.75); t("e7 cash binds pro rata B", e["executed"]["B"], 1.25); t("e8 cash conserved", e["executed"]["A"] + e["executed"]["B"], 5.0)
e = H.execute({"A": 7.5}, {"A": 0.0}, {"A": 100.0}, 100.0); t("e9 supply zero", (e["executed"]["A"], e["unmet"]["A"]), (0.0, 7.5)); raises("e10 negative cash", lambda: H.execute({"A": 1.0}, {"A": 1.0}, {"A": 1.0}, -1.0))
# sales only with a buyer and a settlement basis
t("s1 sale", H.sell(10.0, 4.0, 100.0, "BUYER_CONFIRMED"), 4.0); t("s2 no basis", H.sell(10.0, 4.0, 100.0, None), 0.0); t("s3 buyer cash binds", H.sell(10.0, 4.0, 1.5, "BUYER_CONFIRMED"), 1.5); t("s4 holdings bind", H.sell(2.0, 4.0, 100.0, "BUYER_CONFIRMED"), 2.0); t("s5 no buyer cash", H.sell(10.0, 4.0, 0.0, "BUYER_CONFIRMED"), 0.0)
# insurance/pension claims are not free cash; expected return and valuation create no cash
t("i1 insurance free cash", H.insurance_free_cash(579.0), 0.0); t("i2 expected income cash", H.expected_income(100.0, 0.05)["cash"], 0.0); t("i3 expected memo", H.expected_income(100.0, 0.05)["memo"], 5.0)
v = H.valuation(100.0, 0.1); t("v1 no cash", v["cash_change"], 0.0); t("v2 holding after", v["holding_after"], 110.0); raises("v3 below -100%", lambda: H.valuation(100.0, -1.5))
# foreign assets: demand retained; execution only with supply AND currency AND settlement basis
fd = H.foreign_demand(5.0, None, 10.0, None); t("g1 demand kept", fd["demand"], 5.0); t("g2 not executed", fd["executed"], 0.0); t("g3 status", fd["status"], "LIMITED_STOP_DEMAND_ONLY")
fd = H.foreign_demand(5.0, "USD", 3.0, "CONTRACT"); t("g4 executed up to supply", fd["executed"], 3.0); t("g5 status", fd["status"], "EXECUTED"); t("g6 no supply", H.foreign_demand(5.0, "USD", 0.0, "CONTRACT")["executed"], 0.0); t("g7 no currency", H.foreign_demand(5.0, None, 3.0, "CONTRACT")["executed"], 0.0)
# no double counting with fixed ROW acquisition by firms
t("r1 remaining supply after firm acquisition", H.remaining_supply(15.0, 15.0), 0.0); t("r2 partial", H.remaining_supply(15.0, 6.0), 9.0); raises("r3 acquisition above supply", lambda: H.remaining_supply(5.0, 6.0))
# entries: new issue vs secondary; both balanced
ni = H.purchase_entries("NEW_ISSUE", "HH", "NFC", 4.0); t("n1 new issue balanced", H.balanced(ni), True); sc = H.purchase_entries("SECONDARY", "HH", "FIN", 4.0); t("n2 secondary balanced", H.balanced(sc), True)
t("n3 new issue creates liability", sum(a for h, i, s, a in ni if s == "L"), 4.0); t("n4 secondary creates no liability", sum(a for h, i, s, a in sc if s == "L"), 0.0); raises("n5 kind", lambda: H.purchase_entries("X", "HH", "FIN", 1.0)); t("n6 unbalanced detected", H.balanced([("HH", "DEP", "A", -1.0)]), False)
# carry
t("c1 closing", H.close_deposit(10.0, 100.0, 90.0, 5.0), 15.0); raises("c2 negative", lambda: H.close_deposit(0.0, 1.0, 2.0, 0.0))
# OFF default and trial ledger
t("o1 default off", H.ENABLED, False)
L = H.TrialLedger(); L.stage("a", [("x", 1.0)]); L.discard(); t("l1 discard", L.committed(), []); L.stage("b", [("x", 2.0)]); L.commit(); t("l2 once", L.committed(), [("x", 2.0)]); raises("l3 recommit", lambda: L.stage("b", []), PermissionError)
# future information blocked: funds do not depend on next-year income
f1 = H.household_funds(10.0, 50.0, 20.0, 5.0, 1.0); f2 = H.household_funds(10.0, 50.0, 20.0, 5.0, 1.0); t("z1 deterministic", f1 == f2, True)
print(f"tests {ok}/{n}"); sys.exit(0 if ok == n else 1)
