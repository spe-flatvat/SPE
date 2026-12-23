"""Hand vectors fixed BEFORE first run of rowcap.py. usage: python3 -I -B tests_rc.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rowcap as R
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
CL = [(2038, 30.0), (2039, 40.0), (2040, 50.0)]
# plan uses opening deposit ONLY; expected receipts are recorded, never spendable
p = R.plan_payments(10.0, 100.0, 2.0, 15.0, CL); t("p1 coupon", p["coupon"], 2.0); t("p2 redemption from opening only", p["redemption"], 8.0); t("p3 claims", p["claims_paid"], 0.0); t("p4 expected not spendable", p["spendable"], 10.0); t("p5 expected memo", p["expected_memo"], 100.0)
p = R.plan_payments(100.0, 0.0, 2.0, 15.0, CL); t("p6 claims oldest first", p["claims_by_year"], [(2038, 30.0), (2039, 40.0), (2040, 13.0)])
raises("p7 negative", lambda: R.plan_payments(-1.0, 0.0, 0.0, 0.0, []))
# settlement from confirmed receipts, contract first
s = R.settle(0.0, 100.0, 2.0, 15.0, CL, "CONTRACT_FIRST")
t("s1 coupon", s["coupon_paid"], 2.0); t("s2 redemption", s["redemption_paid"], 15.0); t("s3 claims paid", s["claims_paid_by_year"], [(2038, 30.0), (2039, 40.0), (2040, 13.0)]); t("s4 claims unpaid", s["claims_unpaid_by_year"], [(2040, 37.0)]); t("s5 closing", s["closing_deposit"], 0.0); t("s6 unpaid contract", (s["coupon_unpaid"], s["redemption_unpaid"]), (0.0, 0.0))
s = R.settle(10.0, 5.0, 2.0, 15.0, CL, "CONTRACT_FIRST"); t("s7 pool includes opening", (s["coupon_paid"], s["redemption_paid"], s["redemption_unpaid"]), (2.0, 13.0, 2.0)); t("s8 no claim paid", s["claims_total_paid"], 0.0)
s = R.settle(0.0, 100.0, 2.0, 15.0, CL, "CLAIMS_FIRST"); t("s9 claims first", s["claims_paid_by_year"], [(2038, 30.0), (2039, 40.0), (2040, 30.0)]); t("s10 coupon unpaid", (s["coupon_unpaid"], s["redemption_unpaid"]), (2.0, 15.0))
s = R.settle(0.0, 100.0, 2.0, 15.0, CL, "PRO_RATA"); f = 100.0 / 137.0; t("s11 pro rata coupon", s["coupon_paid"], 2.0 * f); t("s12 pro rata total", s["coupon_paid"] + s["redemption_paid"] + s["claims_total_paid"], 100.0)
s = R.settle(0.0, 500.0, 2.0, 15.0, CL, "CONTRACT_FIRST"); t("s13 surplus stays deposit", s["closing_deposit"], 500.0 - 137.0); t("s14 nothing unpaid", s["claims_unpaid_by_year"], [])
s = R.settle(0.0, 0.0, 2.0, 15.0, CL, "CONTRACT_FIRST"); t("s15 zero receipts nothing paid", (s["coupon_paid"], s["redemption_paid"], s["claims_total_paid"], s["closing_deposit"]), (0.0, 0.0, 0.0, 0.0)); t("s16 unpaid claims kept not deleted", sum(a for _, a in s["claims_unpaid_by_year"]), 120.0)
for rule in ("CONTRACT_FIRST", "CLAIMS_FIRST", "PRO_RATA"):
    s = R.settle(3.0, 60.0, 2.0, 15.0, CL, rule); t("s17 funds identity " + rule, s["coupon_paid"] + s["redemption_paid"] + s["claims_total_paid"] + s["closing_deposit"], 63.0); t("s18 nonneg deposit " + rule, s["closing_deposit"] >= 0.0, True)
raises("s19 bad order", lambda: R.settle(0.0, 1.0, 0.0, 0.0, [], "X")); raises("s20 nan receipts", lambda: R.settle(0.0, float("nan"), 0.0, 0.0, [], "CONTRACT_FIRST")); raises("s21 negative claim", lambda: R.settle(0.0, 1.0, 0.0, 0.0, [(2038, -1.0)], "CONTRACT_FIRST"))
# carry: unpaid contract amounts roll into next year's due; claims stay claims
c = R.carry(2.0, 15.0, 0.5, 1.0); t("c1 coupon due", c["coupon_due"], 2.5); t("c2 redemption due", c["redemption_due"], 16.0)
# income account: only confirmed cash is spendable; accrued/estimated/unidentified never become cash
inc = {"import_payments": (25.0, "CONFIRMED_CASH"), "dividend_accrued": (20.0, "ACCRUED"), "third_country": (None, "UNID"), "estimate": (7.0, "ESTIMATED")}
a = R.income_account(inc); t("i1 spendable", a["spendable_cash"], 25.0); t("i2 accrued memo", a["accrued_memo"], 20.0); t("i3 unidentified list", a["unidentified"], ["third_country"]); t("i4 estimated excluded", a["estimated_memo"], 7.0)
raises("i5 bad status", lambda: R.income_account({"x": (1.0, "WISH")})); raises("i6 unid with value", lambda: R.income_account({"x": (1.0, "UNID")})); raises("i7 negative cash", lambda: R.income_account({"x": (-1.0, "CONFIRMED_CASH")}))
# no double counting of an existing import demand
g = R.DemandRegistry(["IMP_HH_2041"]); raises("d1 duplicate id", lambda: g.add("IMP_HH_2041", 5.0)); t("d2 new id", g.add("ROW_EXTRA_2041", 5.0), 5.0); t("d3 total", g.total(), 5.0)
# eligible asset sale: only existing holdings, only against buyer cash; in-kind creates no cash
t("a1 sale limited by holdings", R.sell_eligible(30.0, 10.0, 100.0), 10.0); t("a2 sale limited by buyer cash", R.sell_eligible(30.0, 100.0, 12.0), 12.0); t("a3 sale as requested", R.sell_eligible(30.0, 8.0, 100.0), 8.0); t("a4 in-kind exchange cash", R.exchange_cash(15.0), 0.0); raises("a5 negative", lambda: R.sell_eligible(-1.0, 1.0, 1.0))
# independent issuance request vs purchase wish
t("e1 issue executes min", R.issue(20.0, 15.0, 12.0), 12.0); t("e2 no buyer no issue", R.issue(20.0, 15.0, 0.0), 0.0); t("e3 limit binds", R.issue(5.0, 15.0, 100.0), 5.0); t("e4 need binds", R.issue(20.0, 3.0, 100.0), 3.0)
# BOP residual never funds
b = R.bop_residual(10.0, 1.0, -8.0); t("b1 residual", b["residual"], 3.0); t("b2 auto funding zero", b["auto_funding"], 0.0)
# closing deposit identity
t("k1 closing", R.close_deposit(5.0, 100.0, 90.0, 15.0), 30.0); raises("k2 negative closing", lambda: R.close_deposit(0.0, 10.0, 20.0, 0.0))
# artificial capacity sensitivity is labelled and does not change the observed pool
q = R.haircut(100.0, 0.25); t("h1 pool", q["pool"], 75.0); t("h2 label", q["label"], "ARTIFICIAL_SENSITIVITY_NOT_OBSERVED"); raises("h3 range", lambda: R.haircut(100.0, 1.5))
# future information blocking: plan independent of confirmed receipts
p1 = R.plan_payments(10.0, 100.0, 2.0, 15.0, CL); p2 = R.plan_payments(10.0, 100.0, 2.0, 15.0, CL); t("f1 deterministic", p1 == p2, True)
print(f"tests {ok}/{n}"); sys.exit(0 if ok == n else 1)
