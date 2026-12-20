import sys, os, json, csv
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fin_sector as F, bank_credit as B
V = json.load(open(os.path.join(HERE, "..", "Data", "Hand_Vectors.json"))); R = []
def t(n, ok, d=""): R.append((n, "PASS" if ok else "FAIL", d)); print("PASS" if ok else "FAIL", n, d)
cl = lambda a, b, tol=1e-9: abs(a - b) <= tol
v = V["V1_budget_competition"]; r = B.allocate(v["requested"], v["order"], v["liquidity"], v["liq_coef"], v["cap_vol"])
t("T1 budget competition in fixed order, finite liquidity (V1)", all(cl(r["approved"][k], v["approved"][k]) for k in v["approved"]) and cl(r["liquidity_left"], v["liquidity_left"]) and r["reasons"]["B"] == "PARTIAL_LIQUIDITY" and r["reasons"]["C"] == "REJECT_LIQUIDITY")
v = V["V2_score_order"]; o = B.order_by_score(v["scores"]); r = B.allocate(v["requested"], o, v["liquidity"], v["liq_coef"]); t("T2 net-score order allocates the same pool differently (V2)", all(cl(r["approved"][k], v["approved"][k]) for k in v["approved"]))
v = V["V3_hurdle"]; o = B.order_by_score(v["scores"], v["hurdle"]); r = B.allocate(v["requested"], o, v["liquidity"], v["liq_coef"]); t("T3 below-hurdle candidate excluded, request kept as unmet (V3)", all(cl(r["approved"][k], v["approved"][k]) for k in v["approved"]) and cl(r["unmet"]["A"], 10.0) and r["reasons"]["A"] == "EXCLUDED")
v = V["V4_screen"]; a, why = B.credit_screen(v["request"], v["repay_capacity"], v["payback_years"]); t("T4 credit screen by repayment capacity (V4)", cl(a, v["approved"]) and why == "PARTIAL_REPAYMENT_CAPACITY")
t("T4b negative repayment capacity rejected", B.credit_screen(10, -1, 3)[0] == v["neg_capacity_approved"] and B.credit_screen(10, -1, 3)[1] == "REJECT_REPAYMENT_CAPACITY")
t("T4c existing debt above the limit rejected (not masked as zero room)", B.credit_screen(10, 5, 3, existing_debt=610.8, debt_limit=597.5) == (0.0, "REJECT_OVER_LIMIT"))
t("T4d collateral unconfirmed rejected", B.credit_screen(10, 5, 3, collateral_ok=False) == (0.0, "REJECT_COLLATERAL_UNCONFIRMED"))
v = V["V5_loan_entries"]; b = F.post(F.new_book(), B.loan_entries(v["x"], "FIN", "NFC"), allow_negative=True)
t("T5 loan creates a loan and the deposit liability (V5)", cl(F.get(b, "FIN", "LOAN", "A"), v["bank_loan_asset"]) and cl(F.get(b, "NFC", "DEP", "A"), v["borrower_deposit"]) and cl(F.get(b, "FIN", "DEP", "L"), v["bank_deposit_liability"]))
v = V["V6_claim_purchase"]; b = F.new_book(); F.set_(b, "NFC", "CLAIM", "A", 10.0); F.set_(b, "NFC", "EQ", "L", 10.0); b = F.post(b, B.claim_purchase_entries(v["face"], v["price"], "FIN", "NFC"), allow_negative=True)
t("T6 external claim purchase: discount is the seller's loss, claim booked at price (V6)", cl(F.get(b, "NFC", "DEP", "A"), v["seller_deposit"]) and cl(F.get(b, "FIN", "CLAIM", "A"), v["bank_claim"]) and cl(F.get(b, "NFC", "EQ", "L"), 10.0 + v["seller_equity_change"]))
v = V["V7_recovery_and_loss"]; b = F.new_book()
for s, i, k, x in (("FIN", "CLAIM", "A", 8.0), ("ROW", "CLAIM", "L", 8.0), ("ROW", "DEP", "A", 5.0), ("FIN", "EQ", "L", 8.0), ("ROW", "EQ", "L", 5.0)): F.set_(b, s, i, k, x)
F.set_(b, "ROW", "EQ", "L", 5.0 - 8.0 + 8.0)
b = F.post(b, B.recovery_entries(v["recovered"], "FIN", "ROW"), allow_negative=True); b = F.post(b, B.loss_entries(v["loss"], "FIN"), allow_negative=True)
t("T7 recovery to the current holder, then a loss against equity (V7)", cl(F.get(b, "FIN", "CLAIM", "A"), v["bank_claim_after"]) and cl(F.get(b, "FIN", "EQ", "L"), 8.0 + v["bank_equity_change"]))
v = V["V8_repay"]; b = F.new_book()
for s, i, k, x in (("FIN", "LOAN", "A", 10.0), ("NFC", "LOAN", "L", 10.0), ("NFC", "DEP", "A", 7.0), ("FIN", "DEP", "L", 7.0), ("FIN", "EQ", "L", 0.0)): F.set_(b, s, i, k, x)
b = F.post(b, B.repay_entries(v["x"], "FIN", "NFC"), allow_negative=True); t("T8 repayment reduces loan and borrower deposit (V8)", cl(F.get(b, "FIN", "LOAN", "A"), v["loan_after"]) and cl(F.get(b, "NFC", "DEP", "A"), v["borrower_deposit_after"]))
try: F.post(b, B.repay_entries(50.0, "FIN", "NFC")); ok = False
except ValueError: ok = True
t("T8b repayment above the borrower's deposit refused (no fictitious funds)", ok)
v = V["V9_pipeline"]; p = B.Pipeline()
for st in ("wish", "applied", "approved", "executed"): p.register("NFC2049", st, v[st])
try: p.register("NFC2049", "executed", 1.0); ok = False
except RuntimeError: ok = True
t("T9 wish/application/approval/execution are distinct stages, once each (V9)", ok)
try: B.Pipeline().register("x", "applied", 1.0); ok = False
except ValueError: ok = True
p2 = B.Pipeline(); p2.register("y", "wish", 5.0)
try: p2.register("y", "applied", 6.0); ok2 = False
except ValueError: ok2 = True
t("T9b a stage without the previous stage, or above it, is refused", ok and ok2)
v = V["V10_zero_liquidity"]; r = B.allocate({"A": 50.0, "B": 40.0}, ["A", "B"], v["liquidity"], 0.2)
t("T10 zero liquidity: nothing approved, all requests kept as unmet (V10)", cl(sum(r["approved"].values()), v["approved_total"]) and cl(sum(r["unmet"].values()), v["unmet"]))
h = B.HolderRegister(); h.register("c1", "FIN")
try: h.register("c1", "NFC"); ok = False
except RuntimeError: ok = True
t("T11 a claim has one current holder; second registration (previous seller) rejected; recovery goes to the holder", ok and h.recovery_payee("c1") == "FIN")
t("T12 risk-adjusted yield with loss multiplier", cl(B.risk_adjusted(0.0095, 0.0025, 2.0), 0.0070) and cl(B.risk_adjusted(0.0095, 0.0025, 1.0), 0.0095))
Q = B.Session(True); Q.trial(2030, {}); a = Q.commit(); Q.trial(2030, {})
try: Q.commit(); d = False
except RuntimeError: d = True
t("T13 trial/commit and duplicate commit rejection", a and d)
Q = B.Session(True); Q.trial(1, 1); Q.discard(); t("T13b discard", Q.committed == {})
Q = B.Session(False); Q.trial(1, 1); t("T13c OFF preserves state", Q.commit() is False and Q.committed == {})
import random; random.seed(20261220); bad = 0
for k in range(500):
    req = {c: random.random() * 50 for c in "ABCD"}; liq = random.random() * 20; r = B.allocate(req, list("ABCD"), liq, 0.1816, 1e9)
    if sum(r["approved"][c] * 0.1816 for c in "ABCD") > liq + 1e-9 or any(r["approved"][c] > req[c] + 1e-12 or r["approved"][c] < 0 for c in "ABCD") or abs(sum(r["unmet"][c] + r["approved"][c] for c in "ABCD") - sum(req.values())) > 1e-9: bad += 1
t("T14 500 random allocations: liquidity never exceeded, approved within request, unmet + approved = requested", bad == 0, f"violations {bad}")
with open(os.path.join(HERE, "..", "Results", "Test_Results.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["test", "status", "detail"]); w.writerows(R)
print("TOTAL", len(R), "PASS", sum(r[1] == "PASS" for r in R), "FAIL", sum(r[1] == "FAIL" for r in R))
