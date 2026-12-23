"""Hand vectors fixed BEFORE first run of alloc.py. usage: python3 -I -B tests_al.py"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alloc as A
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
# contract schedule: due(c) = principal*min(1, rate*(year-c)) - paid ; cohorts are (year, principal, paid)
C1 = [(2038, 100.0, 0.0)]
t("d1 age2", A.contract_due(C1, 2040)["total"], 40.0); t("d2 age5 full", A.contract_due(C1, 2043)["total"], 100.0); t("d3 beyond maturity capped", A.contract_due(C1, 2050)["total"], 100.0); t("d4 same year zero", A.contract_due(C1, 2038)["total"], 0.0); t("d5 earlier year zero", A.contract_due(C1, 2030)["total"], 0.0)
t("d6 paid reduces", A.contract_due([(2038, 100.0, 30.0)], 2040)["total"], 10.0); t("d7 overpaid cohort contributes zero", A.contract_due([(2038, 100.0, 50.0)], 2040)["total"], 0.0)
C2 = [(2036, 10.0, 8.0), (2037, 20.0, 0.0)]; r = A.contract_due(C2, 2041); t("d8 per cohort", r["by_cohort"], [(2036, 2.0), (2037, 16.0)]); t("d9 total", r["total"], 18.0)
raises("d10 negative principal", lambda: A.contract_due([(2038, -1.0, 0.0)], 2040)); raises("d11 paid above principal", lambda: A.contract_due([(2038, 1.0, 2.0)], 2040)); raises("d12 bad rate", lambda: A.contract_due(C1, 2040, rate=0.0))
t("d13 other rate", A.contract_due(C1, 2040, rate=0.25)["total"], 50.0)
# oldest-first payment
r = A.pay_oldest_first(C2, 2041, 5.0); t("p1 first cohort first", r["cohorts"], [(2036, 10.0, 10.0), (2037, 20.0, 3.0)]); t("p2 spent", r["spent"], 5.0); t("p3 unspent", r["unspent"], 0.0)
r = A.pay_oldest_first(C2, 2041, 20.0); t("p4 overpay", (r["spent"], r["unspent"], r["arrears"]), (18.0, 2.0, 0.0)); r = A.pay_oldest_first(C2, 2041, 0.0); t("p5 zero payment arrears", r["arrears"], 18.0)
r = A.pay_oldest_first([(2037, 20.0, 0.0), (2036, 10.0, 8.0)], 2041, 5.0); t("p6 order by cohort year not list order", r["cohorts"], [(2037, 20.0, 3.0), (2036, 10.0, 10.0)])
raises("p7 negative payment", lambda: A.pay_oldest_first(C2, 2041, -1.0)); t("p8 conservation", sum(c[2] for c in A.pay_oldest_first(C2, 2041, 7.0)["cohorts"]) - sum(c[2] for c in C2), 7.0)
# allocation of one year's realised cash between contract principal and investment (F funds, D due, I planned investment)
t("a1 senior", A.allocate(10.0, 8.0, 6.0, "CONTRACT_SENIOR"), dict(principal=8.0, investment=2.0, arrears=0.0, leftover=0.0, unfunded_investment=4.0))
t("a2 senior short", A.allocate(5.0, 8.0, 6.0, "CONTRACT_SENIOR"), dict(principal=5.0, investment=0.0, arrears=3.0, leftover=0.0, unfunded_investment=6.0))
t("a3 ample", A.allocate(20.0, 8.0, 6.0, "CONTRACT_SENIOR"), dict(principal=8.0, investment=6.0, arrears=0.0, leftover=6.0, unfunded_investment=0.0))
t("a4 invest first", A.allocate(10.0, 8.0, 6.0, "INVEST_FIRST"), dict(principal=4.0, investment=6.0, arrears=4.0, leftover=0.0, unfunded_investment=0.0))
q = A.allocate(14.0, 8.0, 6.0, "PRO_RATA_ALL"); t("a5 pro rata exact funds", (q["principal"], q["investment"]), (8.0, 6.0)); q = A.allocate(7.0, 8.0, 6.0, "PRO_RATA_ALL"); t("a6 pro rata principal", q["principal"], 4.0); t("a7 pro rata investment", q["investment"], 3.0); t("a8 pro rata arrears", q["arrears"], 4.0)
t("a9 zero funds", A.allocate(0.0, 8.0, 6.0, "CONTRACT_SENIOR")["investment"], 0.0); t("a10 zero due", A.allocate(10.0, 0.0, 6.0, "CONTRACT_SENIOR")["investment"], 6.0); t("a11 zero everything", A.allocate(0.0, 0.0, 0.0, "PRO_RATA_ALL")["principal"], 0.0)
raises("a12 bad rule", lambda: A.allocate(1.0, 1.0, 1.0, "X")); raises("a13 negative funds", lambda: A.allocate(-1.0, 1.0, 1.0, "CONTRACT_SENIOR")); raises("a14 nan", lambda: A.allocate(float("nan"), 1.0, 1.0, "CONTRACT_SENIOR"))
for rule in ("CONTRACT_SENIOR", "PRO_RATA_ALL", "INVEST_FIRST"):
    q = A.allocate(10.0, 8.0, 6.0, rule); t("a15 funds identity " + rule, q["principal"] + q["investment"] + q["leftover"], 10.0)
# single-valued: the same inputs always give the same split (no family)
t("a16 deterministic", A.allocate(10.0, 8.0, 6.0, "CONTRACT_SENIOR") == A.allocate(10.0, 8.0, 6.0, "CONTRACT_SENIOR"), True)
# double entry for principal payment: firm deposit -, bank loan -, arrears memo
j = A.journal_principal(7.0, 8.0); t("j1 balanced", round(sum(v for _, v in j["postings"]), 12), 0.0); t("j2 arrears claim", j["arrears_claim"], 1.0); t("j3 firm deposit", dict(j["postings"])["FIRM.DEP"], -7.0); t("j4 bank loan", dict(j["postings"])["BANK.LOAN"], -7.0)
raises("j5 paid above due", lambda: A.journal_principal(9.0, 8.0)); t("j6 full payment no arrears", A.journal_principal(8.0, 8.0)["arrears_claim"], 0.0)
# two-year roll with frozen pools: scheduled due of year 2 (S2) plus carried arrears
r = A.roll_two_years(10.0, 10.0, 8.0, 5.0, 6.0, 6.0, "CONTRACT_SENIOR"); t("r1 principal", (r["principal"][0], r["principal"][1]), (8.0, 5.0)); t("r2 investment", (r["investment"][0], r["investment"][1]), (2.0, 5.0)); t("r3 final arrears", r["arrears_end"], 0.0)
r = A.roll_two_years(10.0, 10.0, 8.0, 5.0, 6.0, 6.0, "INVEST_FIRST"); t("r4 principal", (r["principal"][0], r["principal"][1]), (4.0, 4.0)); t("r5 investment", (r["investment"][0], r["investment"][1]), (6.0, 6.0)); t("r6 totals", (r["total_principal"], r["total_investment"], r["arrears_end"]), (8.0, 12.0, 5.0))
r = A.roll_two_years(10.0, 10.0, 8.0, 5.0, 6.0, 6.0, "PRO_RATA_ALL"); t("r7 funds fully used", round(r["total_principal"] + r["total_investment"], 9), 20.0); t("r8 carried arrears", r["arrears_end"] >= 0.0, True)
# compatibility of a redundant equation set: left-null combination of residuals must vanish
t("c1 consistent", A.compatibility([0.894, 0.447], [1e-4, -2e-4]), 0.894e-4 - 0.894e-4, 1e-12); t("c2 incompatible", A.compatibility([0.894, 0.447], [1e-4, 0.0]), 0.894e-4, 1e-12); raises("c3 length", lambda: A.compatibility([1.0], [1.0, 2.0]))
t("c4 classify consistent", A.classify_redundancy(1e-12, 1e-9), "CONSISTENT_REDUNDANCY"); t("c5 classify incompatible", A.classify_redundancy(1.01e-4, 1e-9), "INCOMPATIBLE"); t("c6 classify marginal", A.classify_redundancy(1e-7, 1e-9), "MARGINAL")
# opening plan uses only opening information; realised cash is never used for planning
p = A.opening_plan(opening_usable=5.0, expected_cash=20.0, due=12.0, planned_investment=30.0, floor_room=0.0)
t("o1 planned principal", p["planned_principal"], 12.0); t("o2 planned investment from own", p["planned_investment_own"], 13.0); t("o3 credit request", p["credit_request"], 17.0)
t("o4 no request when funds suffice", A.opening_plan(50.0, 20.0, 12.0, 30.0, 0.0)["credit_request"], 0.0); t("o5 legacy room reduces request", A.opening_plan(5.0, 20.0, 12.0, 30.0, 10.0)["credit_request"], 7.0)
t("o6 shortage even before investment", A.opening_plan(0.0, 5.0, 12.0, 30.0, 0.0)["planned_principal"], 5.0); t("o7 shortage request", A.opening_plan(0.0, 5.0, 12.0, 30.0, 0.0)["credit_request"], 30.0)
# bank approval is an external input and only min(approval, request) is executed
t("b1 executed", A.execute_credit(17.0, 10.0), 10.0); t("b2 zero approval", A.execute_credit(17.0, 0.0), 0.0); t("b3 approval above request", A.execute_credit(17.0, 50.0), 17.0); raises("b4 negative", lambda: A.execute_credit(-1.0, 1.0))
# stage separation: planning with an expectation, settlement only with realised cash
s = A.staged_year(opening_usable=5.0, expected_cash=20.0, realised_cash=8.0, due=12.0, planned_investment=30.0, floor_room=0.0, approval=10.0, rule="CONTRACT_SENIOR")
t("s1 planned request", s["plan"]["credit_request"], 17.0); t("s2 executed credit", s["credit_executed"], 10.0); t("s3 funds realised", s["funds"], 5.0 + 8.0 + 10.0); t("s4 principal", s["alloc"]["principal"], 12.0); t("s5 investment", s["alloc"]["investment"], 11.0)
s2 = A.staged_year(5.0, 20.0, 80.0, 12.0, 30.0, 0.0, 10.0, "CONTRACT_SENIOR"); t("s6 planning independent of realised cash", s2["plan"] == s["plan"], True)
s3 = A.staged_year(5.0, 20.0, 8.0, 12.0, 30.0, 0.0, 0.0, "CONTRACT_SENIOR"); t("s7 no approval no credit", (s3["credit_executed"], s3["alloc"]["principal"], s3["alloc"]["investment"]), (0.0, 12.0, 1.0))
s4 = A.staged_year(0.0, 20.0, 0.0, 12.0, 30.0, 0.0, 0.0, "CONTRACT_SENIOR"); t("s8 expectation never spent", (s4["funds"], s4["alloc"]["principal"], s4["alloc"]["arrears"]), (0.0, 0.0, 12.0))
print(f"tests {ok}/{n}"); sys.exit(0 if ok == n else 1)
