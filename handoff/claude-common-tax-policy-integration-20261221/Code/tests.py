"""Hand-vector tests.  Expected values were derived BY HAND and written here before tax_policy.py was first executed (the module had been drafted, not run)."""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tax_policy as T
from fulfilment import Session
res = []
def ok(name, cond, detail=""): res.append((name, bool(cond), detail))
def near(a, b, t=1e-9): return abs(a - b) <= t
def raises(f, *a, **k):
    try: f(*a, **k)
    except ValueError: return True
    return False

# V1 F rate switches (formal text table)
ok("V1a F 2026 STD 10%", near(T.rate_f(2026, T.STD), .10)); ok("V1b F 2027 FOOD 1%", near(T.rate_f(2027, T.FOOD), .01)); ok("V1c F 2029 FOOD 1%", near(T.rate_f(2029, T.FOOD), .01))
ok("V1d F 2030 FOOD 8%", near(T.rate_f(2030, T.FOOD), .08)); ok("V1e F 2030 STD 8%", near(T.rate_f(2030, T.STD), .08))
ok("V1f F 2033 STD 5%", near(T.rate_f(2033, T.STD), .05)); ok("V1g F 2033 MED 5% (broadening)", near(T.rate_f(2033, T.MED), .05))
ok("V1h F 2032 MED outside base", T.rate_f(2032, T.MED) is None); ok("V1i F 2035 FOOD 5%", near(T.rate_f(2035, T.FOOD), .05))
# V2 N3 planned and category rule
ok("V2a N3 2029 .10", near(T.rate_n3_planned(2029), .10)); ok("V2b N3 2031 .10", near(T.rate_n3_planned(2031), .10)); ok("V2c N3 2032 .12", near(T.rate_n3_planned(2032), .12))
ok("V2d N3 2034 .15", near(T.rate_n3_planned(2034), .15)); ok("V2e N3 2038 .18", near(T.rate_n3_planned(2038), .18)); ok("V2f N3 2055 .20", near(T.rate_n3_planned(2055), .20))
ok("V2g N3 2029 FOOD 8% (reduced rate still in force)", near(T.rate_n3(2029, T.FOOD, .10), .08)); ok("V2h N3 2030 FOOD = standard (abolished)", near(T.rate_n3(2030, T.FOOD, .10), .10))
ok("V2i N3 2033 STD executed .12", near(T.rate_n3(2033, T.STD, .12), .12)); ok("V2j N3 MED outside", T.rate_n3(2040, T.MED, .20) is None)
# V3 tax-inclusive conversion
ok("V3a 110 @10% -> 10", near(T.vat_in_gross(110, .10), 10.0)); ok("V3b 105 @5% -> 5", near(T.vat_in_gross(105, .05), 5.0)); ok("V3c net_of_vat 110 @10% -> 100", near(T.net_of_vat(110, .10), 100.0))
# V4 broadening share
ok("V4 broaden thirds", near(T.broaden_share_f(2032, T.MED), 0) and near(T.broaden_share_f(2033, T.MED), 1/3) and near(T.broaden_share_f(2034, T.MED), 2/3) and near(T.broaden_share_f(2035, T.MED), 1) and near(T.broaden_share_f(2040, T.STD), 0))
# V5 F 2033 vat_year, unidentified base separated
r = T.vat_year("F", 2033, {T.STD: 105.0, T.MED: 63.0, T.EDU: None})
ok("V5a F 2033 total 6.0", near(r["total"], 6.0), str(r)); ok("V5b unidentified EDU listed, not filled", r["unidentified_bases"] == [T.EDU] and T.EDU not in r["by_cat"])
# V6 SQ 2027 ; V7 N3 2030 / 2029
ok("V6 SQ 2027 total 18", near(T.vat_year("SQ", 2027, {T.STD: 110.0, T.FOOD: 108.0})["total"], 18.0))
ok("V7a N3 2030 exec .10 total 20", near(T.vat_year("N3", 2030, {T.STD: 110.0, T.FOOD: 110.0}, n3_executed=.10)["total"], 20.0)); ok("V7b N3 2029 FOOD 8", near(T.vat_year("N3", 2029, {T.FOOD: 108.0}, n3_executed=.10)["total"], 8.0))
# V8-V15 N3 review
S0 = dict(rate=.10, queue=[])
rate, dec, g, st = T.n3_review(S0, 2032, {2029: 100.0, 2031: 102.01}, False)
ok("V8 executes 2032 step", near(rate, .12) and dec == "ONE_STEP_EXECUTED" and near(g, .01, 1e-9) and st["queue"] == [], f"{rate} {dec} {g}")
rate, dec, g, st = T.n3_review(S0, 2032, {2029: 100.0, 2031: 100.5}, False)
ok("V9a slow step +1pp, step stays queued", near(rate, .11) and dec == "SLOW_ONE_PP" and st["queue"] == [(2032, .12)], f"{rate} {dec} {st}")
rate2, dec2, g2, st2 = T.n3_review(st, 2033, {2030: 100.0, 2032: 103.0}, False)
ok("V9b next year resumes: oldest step executed", near(rate2, .12) and dec2 == "ONE_STEP_EXECUTED" and st2["queue"] == [], f"{rate2} {dec2}")
rate, dec, g, st = T.n3_review(dict(rate=.12, queue=[]), 2034, {2031: 100.0, 2033: 95.0}, False)
ok("V10 severe decline defers, queue keeps 2034 step", near(rate, .12) and dec.startswith("DEFER") and st["queue"] == [(2034, .15)], f"{dec} {g}")
rate, dec, g, st = T.n3_review(S0, 2032, {2029: 100.0, 2031: 110.0}, True)
ok("V11 danger in previous year defers despite growth", near(rate, .10) and dec.startswith("DEFER"))
rate, dec, g, st = T.n3_review(S0, 2032, {2031: 110.0}, False)
ok("V12 no 2-year history defers", dec.startswith("DEFER") and g is None)
ok("V13a current-year information rejected", raises(T.n3_review, S0, 2032, {2029: 100.0, 2031: 100.0, 2032: 101.0}, False))
ok("V13b future information rejected", raises(T.n3_review, S0, 2032, {2029: 100.0, 2031: 100.0, 2033: 99.0}, False))
rate, dec, g, st = T.n3_review(dict(rate=.15, queue=[(2034, .15)]), 2035, {2032: 100.0, 2034: 110.0}, False)
ok("V14 2035 mid-term flag, nothing executed", near(rate, .15) and dec == "MIDTERM_FLAG_NO_STEP" and st["queue"] == [(2034, .15)])
rate, dec, g, st = T.n3_review(dict(rate=.10, queue=[(2032, .12)]), 2034, {2031: 100.0, 2033: 105.0}, False)
ok("V15 no bulk increase: only the oldest step", near(rate, .12) and st["queue"] == [(2034, .15)], f"{rate} {st}")
# V16 accrual: cash / credit split, duplicate rejection, old debt, remittance cap
L = T.TaxLedger()
a = L.accrue("2027:HH:NFC:c:0", T.STD, 110.0, 88.0, 22.0, .10)
ok("V16a accrued 10, cash remit 8, unpaid 2", near(a["accrued"], 10.0) and near(a["cash_remit"], 8.0) and near(a["unpaid"], 2.0), str(a))
ok("V16b receivable posted 2", ("GOV.tax_receivable", "DR", 2.0) in a["entries"] or any(e[0] == "GOV.tax_receivable" and near(e[2], 2.0) for e in a["entries"]))
ok("V16c duplicate accrual rejected", raises(L.accrue, "2027:HH:NFC:c:0", T.STD, 110.0, 88.0, 22.0, .10))
o = L.accrue("old:1", T.STD, 50.0, 50.0, 0.0, .10, kind="OLD_DEBT_COLLECTION")
ok("V16d old-debt collection accrues nothing", o["accrued"] == 0.0 and o["entries"] == [])
L.settle_unpaid("2027:HH:NFC:c:0", T.STD, 2.0)
ok("V16e remittance beyond unpaid rejected", raises(L.settle_unpaid, "2027:HH:NFC:c:0", T.STD, 0.5))
ok("V16f undelivered amount creates no tax (delivered 0)", near(L.accrue("u:1", T.STD, 0.0, 0.0, 0.0, .10)["accrued"], 0.0))
# V17 import at the border, V18 input credit, V19 exempt buyer
ok("V17 import VAT 5 collected in cash", (lambda x: near(x["accrued"], 5.0) and near(x["cash_remit"], 5.0) and near(x["unpaid"], 0.0))(T.TaxLedger().accrue("imp", T.STD, 55.0, 55.0, 0.0, .10, payee_is_row=True)))
ok("V18a credit 5 -> net 5", (lambda x: near(x["accrued"], 10.0) and near(x["input_credit"], 5.0) and near(x["cash_remit"], 5.0))(T.TaxLedger().accrue("s", T.STD, 110.0, 110.0, 0.0, .10, input_credit=T.input_tax_credit(55.0, .10))))
ok("V18b credit capped by output tax (no silent refund)", near(T.TaxLedger().accrue("s2", T.STD, 110.0, 110.0, 0.0, .10, input_credit=12.0)["cash_remit"], 0.0))
ok("V18c vat_filing negative = explicit refund claim", near(T.vat_filing(10.0, 12.0), -2.0))
ok("V19 exempt buyer: no input credit (損税 stays)", near(T.input_tax_credit(55.0, .10, taxable_business=False), 0.0))
# V20 rebate
Q = {1: 10, 2: 10, 3: 20, 4: 10, 5: 50}
R = T.RebateLedger(); p = R.plan("F:2036", 2036, 30.0, 20.0, 2.0, False, Q)
ok("V20a pool 8, repay 4, rebate 4", near(p["pool"], 8.0) and near(p["repay"], 4.0) and near(p["rebate"], 4.0), str(p["pool"]))
ok("V20b quintile split 1:2:1", all(near(dict((f[0], f[2]) for f in p["flows"]).get(k, -1), v) for k, v in {"HH_Q2.deposit": 1.0, "HH_Q3.deposit": 2.0, "HH_Q4.deposit": 1.0}.items()))
ok("V20c duplicate distribution rejected", raises(R.plan, "F:2036", 2036, 30.0, 20.0, 2.0, False, Q))
R2 = T.RebateLedger(); c = R2.plan("F:2037", 2037, 30.0, 20.0, 2.0, True, Q)
ok("V20d crisis deferral: carried 8, nothing paid, id not consumed", near(c["carry"], 8.0) and c["repay"] == 0 and c["rebate"] == 0 and "F:2037" not in R2.done)
ok("V20e before 2036 nothing", near(T.RebateLedger().plan("x", 2035, 99.0, 0.0, 0.0, False, Q)["pool"], 0.0))
ok("V20f negative increase gives pool 0", near(T.RebateLedger().plan("y", 2040, 10.0, 20.0, 0.0, False, Q)["pool"], 0.0))
ok("V20g overlap larger than increase gives pool 0 (no double rebate)", near(T.RebateLedger().plan("z", 2040, 22.0, 20.0, 5.0, False, Q)["pool"], 0.0))
# V21 OFF regression: SQ rule is year-independent
b = {T.STD: 110.0, T.FOOD: 108.0, T.MED: 50.0}
ok("V21 SQ rule identical for 2026..2055 (OFF regression)", all(near(T.vat_year("SQ", y, b)["total"], 18.0) for y in range(2026, 2056)))
# V22 remainder, V23 corp, V24 inputs
ok("V22 remainder 10", near(T.sq_unidentified_remainder(20.0, {T.STD: 110.0}), 10.0)); ok("V23 corp 23", near(T.corporate_tax(100.0, .23), 23.0))
ok("V24a negative rejected", raises(T.vat_in_gross, -1.0, .1)); ok("V24b NaN rejected", raises(T.vat_in_gross, float("nan"), .1))
# V25 trial/commit/discard
s = Session({"x": 1}); s.trial(); s.state["x"] = 5; s.discard()
ok("V25a discard restores", s.state["x"] == 1); s.trial(); s.state["x"] = 7; tok = s.commit()
ok("V25b commit keeps; duplicate token rejected", s.state["x"] == 7 and raises(s.commit_token, tok))
n = sum(1 for r_ in res if r_[1])
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Results", "Test_Results.csv")
with open(out, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["test", "passed", "detail"]); w.writerows(res)
for r_ in res:
    if not r_[1]: print("FAIL", r_)
print(f"{n}/{len(res)}"); sys.exit(0 if n == len(res) else 1)
