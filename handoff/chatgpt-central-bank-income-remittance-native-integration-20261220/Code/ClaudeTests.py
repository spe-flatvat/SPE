import sys, os, json, csv
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fin_sector as F, central_bank as C
V = json.load(open(os.path.join(HERE, "..", "Data", "Hand_Vectors.json"))); R = []
def t(n, ok, d=""): R.append((n, "PASS" if ok else "FAIL", d)); print("PASS" if ok else "FAIL", n, d)
cl = lambda a, b, tol=1e-9: abs(a - b) <= tol
v = V["H1_income"]; r = C.income_statement(v["coupon"], v["other_income"], v["reserve_interest"], v["other_cost"], v["special_realized"], v["carried_loss_open"], v["tax_rate"])
t("T1 income statement normal (H1)", all(cl(r[k], v[k]) for k in ("ordinary", "pretax", "tax", "surplus", "carried_loss_new")))
v = V["H2_appropriation"]; a = C.appropriation(v["surplus"], v["legal_rate"], v["dividend"]); t("T2 appropriation: legal reserve then remittance (H2)", cl(a["legal"], v["legal"]) and cl(a["remit"], v["remit"]) and cl(a["legal"] + a["dividend"] + a["remit"], v["surplus"]))
v = V["H3_loss"]; r = C.income_statement(v["coupon"], v["other_income"], v["reserve_interest"], v["other_cost"], 0.0, 0.0, 0.02)
t("T3 loss year: no tax, no surplus, no remittance, loss carried (H3)", cl(r["ordinary"], v["ordinary"]) and r["tax"] == 0 and r["surplus"] == 0 and cl(r["carried_loss_new"], v["carried_loss_new"]) and C.appropriation(r["surplus"])["remit"] == 0)
r2 = C.income_statement(v["next_ordinary"], 0, 0, 0, 0, r["carried_loss_new"], 0.02); t("T3b next year: carried loss offsets first (H3)", cl(r2["available"], v["next_available"]) and cl(r2["tax"], v["next_tax"]) and cl(r2["surplus"], v["next_surplus"]))
v = V["H4_schedule"]; s1 = C.remittance_step(0.0, v["declared"], v["cash_t1"]); s2 = C.remittance_step(s1["due_close"], 0.0, v["cash_t2"])
t("T4 cash-limited settlement; unpaid retained then paid (H4)", cl(s1["paid"], v["paid_t1"]) and cl(s1["due_close"], v["unpaid_t1"]) and cl(s2["paid"], v["paid_t2"]) and cl(s2["due_close"], v["unpaid_t2"]))
t("T4b settlement lag: nothing paid before the lag elapses, nothing fabricated", C.remittance_step(0.0, 0.931, 5.0, lag_ready=False)["paid"] == 0 and cl(C.remittance_step(0.0, 0.931, 5.0, lag_ready=False)["due_close"], 0.931))
v = V["H5_interest_accrual"]; t("T5 reserve interest only on the confirmed balance (H5)", cl(C.reserve_interest_accrual(v["confirmed_balance"], v["rate"], v["unidentified_balance"]), v["accrual"]) and C.reserve_interest_accrual(0.0, 0.01, 50.0) == 0.0)
v = V["H6_valuation"]; e = C.valuation_effect(v["holding"], v["valuation"]); t("T6 valuation is non-cash and outside surplus (H6)", e["surplus_change"] == 0 and e["cash_change"] == 0 and cl(e["val_reserve"], v["val_reserve_after"]))
def base():
    b = F.new_book()
    for s, i, k, x in (("GOV", "DEP", "A", 50.0), ("BANK", "DEP", "L", 150.0), ("BOJ", "CUSTODY", "A", 2.0), ("BANK", "CUSTODY", "L", 2.0), ("BOJ", "RESERVES", "L", 100.0), ("BANK", "RESERVES", "A", 100.0), ("BOJ", "BOND", "A", 100.0), ("BOJ", "EQ", "L", 2.0), ("BANK", "EQ", "L", 0.0), ("GOV", "EQ", "L", 0.0), ("HH", "DEP", "A", 100.0)):
        F.set_(b, s, i, k, x)
    return b
rv = lambda b: F.total(b, "RESERVES", "L")
v = V["H7_settlement"]; b = base(); b = F.post(b, C.interest_accrual_entries(v["x"]), allow_negative=True)
try: C.settle_interest_reserve_credit(b, v["x"]); ok = False
except PermissionError: ok = True
t("T7 reserve-credit settlement rejected by default (no new reserve supply)", ok)
b2 = C.settle_interest_reserve_credit(b, v["x"], allow_new_reserves=True); t("T7b artificial test only: reserve credit raises total reserves by x (H7)", cl(rv(b2) - rv(base()), v["reserve_credit_total_reserve_change"]) and cl(F.get(b2, "BANK", "RESERVES", "A"), 100.5))
b3 = C.settle_interest_setoff(b, v["x"]); t("T7c set-off against the custody claim: reserves unchanged, custody falls (H7)", cl(rv(b3) - rv(base()), v["setoff_total_reserve_change"]) and cl(F.get(b3, "BOJ", "CUSTODY", "A"), v["setoff_custody_after"]))
try: C.settle_interest_setoff(b, 3.0); ok = False
except ValueError: ok = True
t("T7d set-off larger than the confirmed custody claim rejected", ok)
v = V["H8_remittance_pay"]; b = base(); b = F.post(b, C.declare_remittance_entries(0.3), allow_negative=True)
try: F.post(b, C.pay_remittance_entries(v["x"])); ok = False
except ValueError: ok = True
t("T8 payment larger than payable/cash rejected (no fabricated payment)", ok)
b0 = base(); b0 = F.post(b0, [("BOJ", "CUSTODY", "A", 0.0), ("BOJ", "EQ", "L", 0.0)]); F.set_(b0, "BOJ", "CUSTODY", "A", 2.0)
bd = F.post(b0, C.declare_remittance_entries(0.931), allow_negative=True); bp = F.post(bd, C.pay_remittance_entries(0.931), allow_negative=True)
t("T8b declared then paid (H8): government deposit +x, BOJ custody -x, payable and receivable cleared, reserves unchanged", cl(F.get(bp, "GOV", "DEP", "A"), 50 + v["GOV_DEP"]) and cl(F.get(bp, "BOJ", "CUSTODY", "A"), v["BOJ_CUSTODY_after"]) and cl(F.get(bp, "BOJ", "REMIT_PAYABLE", "L"), 0) and cl(F.get(bp, "GOV", "REMIT_RECV", "A"), 0) and cl(rv(bp), rv(base())))
t("T8c declaration alone is non-cash (government deposit and BOJ custody unchanged)", cl(F.get(bd, "GOV", "DEP", "A"), 50) and cl(F.get(bd, "BOJ", "CUSTODY", "A"), 2.0))
bc = F.post(base(), C.coupon_income_entries(1.0), allow_negative=True); t("T9 coupon income: government deposit -x, BOJ custody +x, bank custody liability +x, no reserve change", cl(F.get(bc, "GOV", "DEP", "A"), 49) and cl(F.get(bc, "BOJ", "CUSTODY", "A"), 3.0) and cl(F.get(bc, "BANK", "CUSTODY", "L"), 3.0) and cl(rv(bc), rv(base())))
v = V["H10_accrual_vs_cash_coupon"]; bk_ = F.post(F.post(base(), C.coupon_accrual_entries(v["accrued"]), allow_negative=True), C.coupon_cash_entries(v["paid"]), allow_negative=True)
t("T9b accrued vs paid coupon (H10): receivable keeps the unpaid part, income on accrual, custody only by cash", cl(F.get(bk_, "BOJ", "COUPON_RECV", "A"), v["BOJ_COUPON_RECV"]) and cl(F.get(bk_, "BOJ", "EQ", "L"), 2.0 + v["BOJ_EQ_change"]) and cl(F.get(bk_, "BOJ", "CUSTODY", "A"), 2.0 + v["BOJ_CUSTODY_change"]) and cl(F.get(bk_, "GOV", "COUPON_PAYABLE", "L"), v["GOV_COUPON_PAYABLE"]) and cl(rv(bk_), rv(base())))
bt = F.post(base(), C.pay_tax_entries(0.5), allow_negative=True); t("T10 tax payment: government deposit +x, custody -x", cl(F.get(bt, "GOV", "DEP", "A"), 50.5) and cl(F.get(bt, "BOJ", "CUSTODY", "A"), 1.5))
bl = F.post(base(), C.legal_reserve_entries(0.1), allow_negative=True); bv = F.post(base(), C.valuation_entries(-5.0), allow_negative=True)
t("T11 legal reserve and valuation entries are non-cash", cl(F.get(bl, "BOJ", "CUSTODY", "A"), 2.0) and cl(F.get(bv, "BOJ", "CUSTODY", "A"), 2.0) and cl(F.get(bv, "BOJ", "BOND", "A"), 95.0))
reg = C.FlowRegister(); reg.register(("BOJ_COUPON", 2030), "BOJ_INCOME", 2.0)
try: reg.register(("BOJ_COUPON", 2030), "GOVERNMENT_REVENUE", 2.0); ok = False
except RuntimeError: ok = True
t("T12 the same item cannot be recorded again as government revenue, bank income or interest paid", ok)
try: F.forbid_diversion("PENSION_FUND", "GOV"); ok = False
except PermissionError: ok = True
t("T13 institutional-asset diversion rejected", ok)
S = C.Session(True); S.trial(2030, {}); a_ = S.commit(); S.trial(2030, {})
try: S.commit(); d = False
except RuntimeError: d = True
t("T14 trial/commit and duplicate commit rejection", a_ and d)
S = C.Session(True); S.trial(1, 1); S.discard(); t("T14b discard", S.committed == {})
S = C.Session(False); S.trial(1, 1); t("T14c OFF preserves state", S.commit() is False and S.committed == {})
v = V["H9_observed_rule"]; ap = C.appropriation(v["surplus_oku"], 0.05, v["dividend_oku"])
t("T15 observed FY2025 rule (H9): legal reserve 5% and remittance reproduce 963 / 18,300 (unit 100M JPY, declared tolerance 0.2)", abs(ap["legal"] - v["legal_oku"]) <= 0.2 and abs(ap["remit"] - v["remit_oku"]) <= 0.2, f"legal diff {abs(ap['legal']-v['legal_oku']):.6f} remit diff {abs(ap['remit']-v['remit_oku']):.13f}")
import random; random.seed(20261220); bad = 0
for k in range(500):
    bk = base(); tot0 = sum(x["A"] - x["L"] for s in bk.values() for x in s.values())
    for y in range(4):
        x = random.random()
        for ent in (C.coupon_income_entries(x), C.interest_accrual_entries(x * 0.5), C.declare_remittance_entries(x * 0.3), C.pay_remittance_entries(x * 0.2), C.pay_tax_entries(x * 0.1), C.legal_reserve_entries(x * 0.01)):
            try: bk = F.post(bk, ent, allow_negative=True)
            except ValueError: pass
    if abs(sum(x["A"] - x["L"] for s in bk.values() for x in s.values()) - tot0) > 1e-9: bad += 1
    if abs(rv(bk) - rv(base())) > 1e-9: bad += 1
t("T16 500 random 4-year chains of coupon/accrual/declaration/payment: consolidated conservation, reserve total unchanged without reserve settlement", bad == 0, f"violations {bad}")
with open(os.path.join(HERE, "..", "Results", "Test_Results.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["test", "status", "detail"]); w.writerows(R)
print("TOTAL", len(R), "PASS", sum(r[1] == "PASS" for r in R), "FAIL", sum(r[1] == "FAIL" for r in R))
