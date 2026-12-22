"""Hand vectors fixed BEFORE first run. usage: python3 -I -B tests_plan.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plan as P, fundalloc as A
n = ok = 0
def t(name, got, exp, tol=1e-12):
    global n, ok; n += 1
    if exp is None or isinstance(exp, (bool, str, list, dict, tuple)): good = got == exp
    else: good = got is not None and abs(got - exp) <= tol
    if good: ok += 1
    else: print("FAIL", name, got, exp)
def raises(name, fn):
    global n, ok; n += 1
    try: fn()
    except ValueError: ok += 1; return
    except Exception as e: print("FAIL wrong exc", name, repr(e)); return
    print("FAIL no raise", name)
# reconcile / floor / bridge (SEED09-like numbers)
t("r1", P.reconcile_funds(28.0, 44.0, 28.0), 44.0); t("r2", P.reconcile_funds(1.0, 91.0, 0.5), 91.5); t("r3 none", P.reconcile_funds(None, 1.0, 1.0), None)
t("f1", P.floor_identity(28.0, 28.0), True); t("f2", P.floor_identity(28.0, 27.0), False); t("f3 tol", P.floor_identity(28.0, 28.0000001), True)
t("b1", P.deposit_bridge(39.0, -112.0, 116.0, -15.0), 28.0)
# expected operating cash
t("e1 persist", P.expected_operating_cash("PERSIST", prev_cash=50.0), 50.0); t("e2 persist none", P.expected_operating_cash("PERSIST"), None)
t("e3 scale", P.expected_operating_cash("SCALE_BOTH", prev_receipts=400.0, prev_disb=350.0, expected_output=495.0, prev_output=500.0), (400.0 - 350.0) * 0.99)
t("e4 scale none", P.expected_operating_cash("SCALE_BOTH", prev_receipts=400.0, prev_disb=None, expected_output=495.0, prev_output=500.0), None)
raises("e5 bad rule", lambda: P.expected_operating_cash("MAGIC")); raises("e6 zero out", lambda: P.expected_operating_cash("SCALE_BOTH", prev_receipts=1.0, prev_disb=1.0, expected_output=1.0, prev_output=0.0))
# apply_payment: instalments (2038,10),(2039,20),(2040,30)
I = [(2040, 30.0), (2038, 10.0), (2039, 20.0)]
pd_, up, lf = P.apply_payment(I, 25.0, "OLDEST_FIRST"); t("a1 paid", pd_, [0.0, 10.0, 15.0]); t("a1 unpaid", up, [(2040, 30.0), (2038, 0.0), (2039, 5.0)]); t("a1 left", lf, 0.0)
pd_, up, lf = P.apply_payment(I, 25.0, "NEWEST_FIRST"); t("a2 paid", pd_, [25.0, 0.0, 0.0]); t("a2 left", lf, 0.0)
pd_, up, lf = P.apply_payment(I, 30.0, "PRO_RATA"); t("a3 paid", [round(x, 12) for x in pd_], [15.0, 5.0, 10.0]); t("a3 left", lf, 0.0, 1e-12)
pd_, up, lf = P.apply_payment(I, 100.0, "OLDEST_FIRST"); t("a4 full", pd_, [30.0, 10.0, 20.0]); t("a4 left", lf, 40.0)
pd_, up, lf = P.apply_payment(I, 0.0, "OLDEST_FIRST"); t("a5 none paid", sum(pd_), 0.0); t("a5 unpaid sum", sum(a for _, a in up), 60.0)
for o in ("OLDEST_FIRST", "NEWEST_FIRST", "PRO_RATA"):
    for f in (0.0, 17.0, 60.0, 90.0):
        pd_, up, lf = P.apply_payment(I, f, o); t(f"cons {o} {f}", sum(pd_) + lf, f, 1e-12); t(f"cap {o} {f}", all(p <= a + 1e-12 for p, (_, a) in zip(pd_, I)), True)
        t(f"claims {o} {f}", sum(a for _, a in up) + sum(pd_), 60.0, 1e-12)
raises("a6 neg funds", lambda: P.apply_payment(I, -1.0, "OLDEST_FIRST")); raises("a7 bad order", lambda: P.apply_payment(I, 1.0, "RANDOM")); raises("a8 neg amt", lambda: P.apply_payment([(2040, -1.0)], 1.0, "OLDEST_FIRST"))
# investment plan: opening 40, expected op 10, due 60, wanted 30, cap 5
pl = P.investment_plan(40.0, 10.0, 60.0, 30.0, 5.0); t("p1 repay", pl["planned_repay"], 50.0); t("p1 short", pl["planned_shortfall"], 10.0); t("p1 int", pl["planned_internal_investment"], 0.0); t("p1 credit", pl["planned_credit"], 5.0); t("p1 unf", pl["unfunded_wanted"], 25.0)
pl = P.investment_plan(100.0, 10.0, 60.0, 30.0, 5.0); t("p2 repay", pl["planned_repay"], 60.0); t("p2 int", pl["planned_internal_investment"], 30.0); t("p2 credit", pl["planned_credit"], 0.0); t("p2 unf", pl["unfunded_wanted"], 0.0)
pl = P.investment_plan(100.0, -20.0, 60.0, 30.0, 5.0); t("p3 int", pl["planned_internal_investment"], 20.0); t("p3 credit", pl["planned_credit"], 5.0); t("p3 unf", pl["unfunded_wanted"], 5.0)
pl = P.investment_plan(10.0, -50.0, 60.0, 30.0, 5.0); t("p4 negative avail", pl["planned_repay"], 0.0); t("p4 short", pl["planned_shortfall"], 60.0)
t("p5 none", P.investment_plan(40.0, None, 60.0, 30.0, 5.0), None)
for args in ((40.0, 10.0, 60.0, 30.0, 5.0), (100.0, 10.0, 60.0, 30.0, 5.0), (0.0, 0.0, 60.0, 30.0, 0.0)):
    pl = P.investment_plan(*args); t(f"pc {args}", pl["planned_investment"] + pl["unfunded_wanted"], args[3], 1e-12); t(f"pcap {args}", pl["planned_credit"] <= args[4] + 1e-12 and pl["planned_repay"] <= args[2] + 1e-12, True)
# reapprove: prior credit not reused
pl = P.investment_plan(40.0, 10.0, 60.0, 30.0, 5.0); r = P.reapprove(pl, 5.0, 8.0, 30.0); t("q1 extra credit", r["extra_credit"], 3.0); r = P.reapprove(pl, 5.0, 5.0, 30.0); t("q2 no extra", r["extra_credit"], 0.0); t("q3 none", P.reapprove(None, 0.0, 1.0, 1.0), None)
# export settlement
s = P.export_settlement(100.0, 0.0); t("x1 paid", s["paid"], 0.0); t("x1 unpaid", s["unpaid"], 100.0); t("x1 off", s["offset"], 0.0); t("x1 id", s["offset_identified"], False)
s = P.export_settlement(100.0, 30.0); t("x2 paid", s["paid"], 30.0); t("x2 unpaid", s["unpaid"], 70.0)
s = P.export_settlement(100.0, 30.0, 50.0); t("x3 off", s["offset"], 50.0); t("x3 unpaid", s["unpaid"], 20.0); t("x3 id", s["offset_identified"], True)
s = P.export_settlement(100.0, 30.0, 500.0); t("x4 off cap by remaining", s["offset"], 70.0); t("x4 unpaid", s["unpaid"], 0.0)
s = P.export_settlement(100.0, 120.0, 50.0); t("x5 paid cap accrued", s["paid"], 100.0); t("x5 off", s["offset"], 0.0)
for a, c, o in ((100.0, 0.0, None), (100.0, 30.0, 50.0), (100.0, 200.0, 10.0), (0.0, 5.0, 5.0)):
    s = P.export_settlement(a, c, o); t(f"xc {a},{c},{o}", s["paid"] + s["offset"] + s["unpaid"], a, 1e-12)
raises("x6 neg accrued", lambda: P.export_settlement(-1.0, 1.0)); raises("x7 none cash", lambda: P.export_settlement(1.0, None)); raises("x8 neg cash", lambda: P.export_settlement(1.0, -1.0))
t("k1", P.required_export_cash_fraction(47.6, 127.0), 47.6 / 127.0); t("k2 neg shortfall", P.required_export_cash_fraction(-3.0, 100.0), 0.0); t("k3 none", P.required_export_cash_fraction(5.0, 0.0), None); t("k4 none shortfall", P.required_export_cash_fraction(None, 5.0), None)
# no ROW auto funding: ROW paid never exceeds own cash
for c in (0.0, 1.0, 50.0): t(f"nofund {c}", P.export_settlement(100.0, c)["paid"] <= c + 1e-12, True)
# ledger reuse: duplicate spending of same source rejected
L = A.Ledger(); L.add_source("dep", 10.0); L.spend("dep", "repay", 6.0); raises("l1 dup", lambda: L.spend("dep", "repay", 1.0)); raises("l2 over", lambda: L.spend("dep", "invest", 5.0)); L.spend("dep", "invest", 4.0); t("l3", L.remaining("dep"), 0.0)
print(f"tests {ok}/{n}"); sys.exit(0 if ok == n else 1)
