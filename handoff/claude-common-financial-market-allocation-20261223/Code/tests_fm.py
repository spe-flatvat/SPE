"""Hand vectors fixed BEFORE the first run. Module under test: finmarket (common financial market)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import finmarket as M
n = 0; ok = 0
def t(name, got, exp, tol=1e-12):
    global n, ok; n += 1
    g = abs(got - exp) <= tol if isinstance(exp, (int, float)) and not isinstance(exp, bool) else got == exp
    ok += bool(g)
    if not g: print("FAIL", name, got, exp)
def raises(name, f, exc):
    global n, ok; n += 1
    try: f()
    except exc: ok += 1; return
    except Exception as e: print("FAIL", name, "wrong exc", type(e)); return
    print("FAIL", name, "no exception")
t("off", M.ENABLED, False)
# allocate: fixed acquisition (priority 0) first, rest pro rata within the same priority
r = M.allocate(10.0, [dict(buyer="NFC", approved=5.0, cash=100.0, priority=0), dict(buyer="HH", approved=6.0, cash=100.0, priority=1)])
t("a1 nfc", r["executed"]["NFC"], 5.0); t("a1 hh", r["executed"]["HH"], 5.0); t("a1 unmet hh", r["unmet"]["HH"], 1.0); t("a1 supply left", r["unmet_supply"], 0.0)
r = M.allocate(10.0, [dict(buyer="A", approved=8.0, cash=100.0, priority=1), dict(buyer="B", approved=12.0, cash=100.0, priority=1)])
t("a2 A", r["executed"]["A"], 4.0); t("a2 B", r["executed"]["B"], 6.0); t("a2 unmet A", r["unmet"]["A"], 4.0); t("a2 unmet B", r["unmet"]["B"], 6.0)
r = M.allocate(10.0, [dict(buyer="A", approved=8.0, cash=3.0, priority=1)])
t("a3 cash cap", r["executed"]["A"], 3.0); t("a3 supply left", r["unmet_supply"], 7.0); t("a3 unmet", r["unmet"]["A"], 5.0)
r = M.allocate(0.0, [dict(buyer="A", approved=8.0, cash=9.0, priority=1)])
t("a4 zero supply", r["executed"]["A"], 0.0); t("a4 unmet", r["unmet"]["A"], 8.0)
r = M.allocate(10.0, [dict(buyer="A", approved=2.0, cash=9.0, priority=1), dict(buyer="B", approved=3.0, cash=9.0, priority=1)])
t("a5 supply exceeds orders", r["executed"]["B"], 3.0); t("a5 left", r["unmet_supply"], 5.0)
r = M.allocate(10.0, [dict(buyer="X", approved=15.0, cash=99.0, priority=0), dict(buyer="HH", approved=4.0, cash=9.0, priority=1)])
t("a6 fixed acquisition above supply is capped", r["executed"]["X"], 10.0); t("a6 hh gets 0", r["executed"]["HH"], 0.0)
raises("a7 negative approval", lambda: M.allocate(5.0, [dict(buyer="A", approved=-1.0, cash=1.0, priority=1)]), ValueError)
raises("a8 negative supply", lambda: M.allocate(-5.0, []), ValueError)
# bank capacity shared by loans and securities
t("b1 room", M.bank_room(100.0, 70.0, 20.0), 10.0)
t("b2 room floored", M.bank_room(100.0, 90.0, 20.0), 0.0)
u = M.bank_underwrite(15.0, 10.0); t("b3 underwritten", u["underwritten"], 10.0); t("b3 unmet", u["unmet"], 5.0)
t("b4 boj automatic underwriting zero", M.central_bank_auto_underwrite(50.0), 0.0)
t("b5 bop residual funding zero", M.bop_residual_funding(50.0), 0.0)
raises("b6 negative cap", lambda: M.bank_room(-1.0, 0.0, 0.0), ValueError)
# government issue room
t("g1 room", M.gov_issue_room(40.0, 7.5), 32.5)
raises("g2 placed above plan", lambda: M.gov_issue_room(5.0, 6.0), ValueError)
# ledger entries
e = M.loan_entries("BANK", "NFC", 10.0); t("l1 balanced", M.balanced(e), True)
t("l1 deposit created", M.deposit_balances(e)["NFC"], 10.0); t("l1 bank deposit liability", M.deposit_balances(e)["BANK"], -10.0)
e2 = e + M.loan_entries("BANK", "NFC", -4.0); t("l2 repay destroys deposit", M.deposit_balances(e2)["NFC"], 6.0); t("l2 balanced", M.balanced(e2), True)
e = M.securities_entries("NEW_ISSUE_CASH", "HH", "GOV", 5.0); t("l3 balanced", M.balanced(e), True); t("l3 hh deposit", M.deposit_balances(e)["HH"], -5.0); t("l3 gov deposit", M.deposit_balances(e)["GOV"], 5.0)
e = M.securities_entries("NEW_ISSUE_BANK_DEPOSIT", "BANK", "GOV", 5.0); t("l4 balanced", M.balanced(e), True); t("l4 gov deposit", M.deposit_balances(e)["GOV"], 5.0); t("l4 bank deposit liability", M.deposit_balances(e)["BANK"], -5.0)
e = M.securities_entries("SECONDARY", "HH", "NFC", 3.0); t("l5 balanced", M.balanced(e), True)
t("l5 no new liability", sum(x for h, i, s, x in e if s == "L"), 0.0)
raises("l6 bad kind", lambda: M.securities_entries("MINT", "HH", "GOV", 1.0), ValueError)
raises("l7 negative deposit", lambda: M.no_negative_deposit({"HH": -0.1}), ValueError)
# round: cash competition across instruments in the fixed order
rd = M.run_round(["GOVBOND", "CORPBOND"], {"GOVBOND": 20.0, "CORPBOND": 20.0},
                 {"GOVBOND": [dict(buyer="HH", approved=8.0, cash=0.0, priority=1)], "CORPBOND": [dict(buyer="HH", approved=6.0, cash=0.0, priority=1)]}, {"HH": 10.0}, {"GOVBOND": "GOV", "CORPBOND": "NFC"})
t("r1 gov first", rd["executed"]["GOVBOND"]["HH"], 8.0); t("r1 corp limited by remaining cash", rd["executed"]["CORPBOND"]["HH"], 2.0)
t("r1 cash left", rd["cash_left"]["HH"], 0.0); t("r1 balanced", M.balanced(rd["entries"]), True); t("r1 hh deposit", M.deposit_balances(rd["entries"])["HH"], -10.0)
t("r1 unmet corp", rd["unmet"]["CORPBOND"]["HH"], 4.0)
rd = M.run_round(["GOVBOND"], {"GOVBOND": 0.0}, {"GOVBOND": [dict(buyer="HH", approved=8.0, cash=0.0, priority=1)]}, {"HH": 10.0}, {"GOVBOND": "GOV"})
t("r2 zero supply no entry", len(rd["entries"]), 0); t("r2 cash intact", rd["cash_left"]["HH"], 10.0)
rd = M.run_round(["GOVBOND"], {"GOVBOND": 10.0}, {"GOVBOND": [dict(buyer="NFC", approved=4.0, cash=0.0, priority=0), dict(buyer="HH", approved=8.0, cash=0.0, priority=1)]}, {"HH": 10.0, "NFC": 4.0}, {"GOVBOND": "GOV"})
t("r3 fixed nfc", rd["executed"]["GOVBOND"]["NFC"], 4.0); t("r3 hh gets rest", rd["executed"]["GOVBOND"]["HH"], 6.0); t("r3 issuer liability", sum(x for h, i, s, x in rd["entries"] if s == "L"), 10.0)
raises("r4 missing buyer cash", lambda: M.run_round(["G"], {"G": 1.0}, {"G": [dict(buyer="Z", approved=1.0, cash=0.0, priority=1)]}, {}, {"G": "GOV"}), KeyError)
# trial / commit once
L = M.TrialLedger(); L.stage("y2030", rd["entries"]); L.discard(); t("t1 discard leaves nothing", len(L.committed()), 0)
L.stage("y2030", rd["entries"]); L.commit(); t("t2 committed", len(L.committed()), len(rd["entries"]))
raises("t3 recommit id", lambda: L.stage("y2030", rd["entries"]), PermissionError)
# foreign execution stays limited
t("f1 foreign without basis", M.foreign_execution(30.0, None, 100.0, None), 0.0)
t("f2 foreign with full basis", M.foreign_execution(30.0, "USD", 20.0, "SETTLE"), 20.0)
# observed composition never forces allocation
t("o1 reference only", M.observed_reference_forces_allocation(), False)
print("tests %d/%d" % (ok, n))
