"""Hand vectors fixed BEFORE first run of workingcap.py. usage: python3 -I -B tests_wc.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import workingcap as Wc
n = ok = 0
def t(name, got, exp, tol=1e-9):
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
# cash operating outflows = sales - operating profit
t("o1", Wc.cash_outflows(1000.0, 100.0), 900.0); t("o2 loss", Wc.cash_outflows(1000.0, -50.0), 1050.0); t("o3 zero sales", Wc.cash_outflows(0.0, 0.0), 0.0); raises("o4 negative outflow", lambda: Wc.cash_outflows(100.0, 150.0)); t("o5 none", Wc.cash_outflows(None, 1.0), None)
# coverage floor = days/365 * outflows
t("c1", Wc.coverage_floor(365.0, 30.0), 30.0); t("c2 zero days", Wc.coverage_floor(365.0, 0.0), 0.0); t("c3 zero outflow", Wc.coverage_floor(0.0, 30.0), 0.0); t("c4 short cycle", Wc.coverage_floor(730.0, 7.0), 14.0); t("c5 long cycle", Wc.coverage_floor(365.0, 90.0), 90.0)
raises("c6 negative days", lambda: Wc.coverage_floor(365.0, -1.0)); t("c7 none", Wc.coverage_floor(None, 30.0), None)
# floor must not include contract payments (no double count with the commitments deduction)
t("f1", Wc.operating_floor(365.0, 30.0, includes_contract=False), 30.0); raises("f2 double count", lambda: Wc.operating_floor(365.0, 30.0, includes_contract=True))
# implied coverage days of an existing floor
t("d1", Wc.implied_coverage_days(30.0, 365.0), 30.0); t("d2", Wc.implied_coverage_days(18.4, 100.0), 18.4 * 3.65, 1e-9); t("d3 zero outflow", Wc.implied_coverage_days(1.0, 0.0), None)
# net trade credit need: receivables 730*30/365=60, inventory 365*20/365=20, payables 365*10/365=10 -> 70
t("w1", Wc.net_trade_credit_need(730.0, 30.0, 365.0, 20.0, 365.0, 10.0), 70.0); t("w2 suppliers finance", Wc.net_trade_credit_need(0.0, 0.0, 0.0, 0.0, 365.0, 10.0), -10.0); t("w3 none", Wc.net_trade_credit_need(730.0, None, 365.0, 20.0, 365.0, 10.0), None)
raises("w4 negative days", lambda: Wc.net_trade_credit_need(730.0, -1.0, 365.0, 20.0, 365.0, 10.0))
# expected operating cash from history only
t("e1 last", Wc.expected_cash([100.0, 120.0], None, "LAST"), 120.0); t("e2 mean3", Wc.expected_cash([90.0, 100.0, 110.0, 130.0], None, "MEAN3"), 340.0 / 3.0); t("e3 growth", Wc.expected_cash([100.0, 120.0], [200.0, 210.0], "LAST_GROWTH"), 126.0)
t("e4 short mean3", Wc.expected_cash([100.0, 120.0], None, "MEAN3"), 110.0); t("e5 empty", Wc.expected_cash([], None, "LAST"), None); t("e6 growth needs 2 gdp", Wc.expected_cash([100.0], [200.0], "LAST_GROWTH"), None)
raises("e7 unknown rule", lambda: Wc.expected_cash([1.0], None, "X")); raises("e8 zero gdp", lambda: Wc.expected_cash([100.0, 120.0], [0.0, 210.0], "LAST_GROWTH"))
h = [90.0, 100.0, 110.0, 130.0, 55.0]; t("e9 future blocking", Wc.expected_cash(h[:4], None, "MEAN3"), Wc.expected_cash([90.0, 100.0, 110.0, 130.0], None, "MEAN3"))
t("x1 error", Wc.expectation_error(120.0, 100.0), -20.0); t("x2 rel", Wc.relative_error(120.0, 100.0), -20.0 / 120.0); t("x3 rel zero", Wc.relative_error(0.0, 5.0), None); t("x4 none", Wc.expectation_error(None, 1.0), None)
# plan revision: realised trial cash replaces expectation; revision = trial - expected
t("r1", Wc.plan_revision(120.0, 100.0), -20.0)
# funding chain vectors (fixed by hand)
c = Wc.fund_chain(opening=100.0, restricted=5.0, floor=40.0, commitments=10.0, operating_cash=20.0, maintenance=30.0, expansion=50.0, legacy_room=5.0, approval=100.0)
t("n1 free", c["opening_discretionary"], 55.0); t("n2 own", c["investment_self_funds"], 65.0); t("n3 request", c["credit_request"], 10.0); t("n4 budget", c["investment_budget"], 80.0); t("n5 unfunded", c["unfunded_prior_uses"], 0.0)
c = Wc.fund_chain(opening=10.0, restricted=0.0, floor=40.0, commitments=30.0, operating_cash=20.0, maintenance=30.0, expansion=50.0, legacy_room=5.0, approval=20.0)
t("s1 free zero", c["opening_discretionary"], 0.0); t("s2 own zero", c["investment_self_funds"], 0.0); t("s3 unfunded", c["unfunded_prior_uses"], 10.0); t("s4 request", c["credit_request"], 75.0); t("s5 budget", c["investment_budget"], 25.0)
c = Wc.fund_chain(opening=10.0, restricted=0.0, floor=40.0, commitments=30.0, operating_cash=20.0, maintenance=30.0, expansion=50.0, legacy_room=5.0, approval=0.0); t("z1 credit zero budget", c["investment_budget"], 5.0)
c = Wc.fund_chain(opening=0.0, restricted=0.0, floor=0.0, commitments=0.0, operating_cash=0.0, maintenance=0.0, expansion=0.0, legacy_room=0.0, approval=50.0); t("z2 zero demand no credit supply", (c["credit_request"], c["investment_budget"]), (0.0, 0.0))
c = Wc.fund_chain(opening=100.0, restricted=0.0, floor=0.0, commitments=0.0, operating_cash=500.0, maintenance=30.0, expansion=50.0, legacy_room=0.0, approval=100.0); t("z3 ample own funds", (c["credit_request"], c["investment_budget"]), (0.0, 600.0))
raises("a1 negative input", lambda: Wc.fund_chain(opening=-1.0, restricted=0.0, floor=0.0, commitments=0.0, operating_cash=0.0, maintenance=0.0, expansion=0.0, legacy_room=0.0, approval=0.0))
raises("a2 restricted above opening", lambda: Wc.fund_chain(opening=10.0, restricted=11.0, floor=0.0, commitments=0.0, operating_cash=0.0, maintenance=0.0, expansion=0.0, legacy_room=0.0, approval=0.0))
raises("a3 nonfinite", lambda: Wc.fund_chain(opening=float("nan"), restricted=0.0, floor=0.0, commitments=0.0, operating_cash=0.0, maintenance=0.0, expansion=0.0, legacy_room=0.0, approval=0.0))
# credit never exceeds request (no unfounded supply)
c = Wc.fund_chain(opening=0.0, restricted=0.0, floor=0.0, commitments=0.0, operating_cash=10.0, maintenance=20.0, expansion=0.0, legacy_room=0.0, approval=1000.0); t("u1 budget capped", c["investment_budget"], 20.0)
# same inputs twice give the same output (pure)
a = Wc.fund_chain(opening=1.0, restricted=0.0, floor=0.0, commitments=0.0, operating_cash=1.0, maintenance=1.0, expansion=1.0, legacy_room=0.0, approval=1.0); b = Wc.fund_chain(opening=1.0, restricted=0.0, floor=0.0, commitments=0.0, operating_cash=1.0, maintenance=1.0, expansion=1.0, legacy_room=0.0, approval=1.0); t("p1 pure", a == b, True)
print(f"tests {ok}/{n}"); sys.exit(0 if ok == n else 1)
