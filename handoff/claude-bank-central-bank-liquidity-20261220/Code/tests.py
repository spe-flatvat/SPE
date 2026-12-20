import sys, os, json, csv
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fin_sector as F, cb_liquidity as L
V = json.load(open(os.path.join(HERE, "..", "Data", "Hand_Vectors.json"))); R = []
def t(n, ok, d=""): R.append((n, "PASS" if ok else "FAIL", d)); print("PASS" if ok else "FAIL", n, d)
cl = lambda a, b, tol=1e-9: abs(a - b) <= tol
v = V["V1_liquidity"]; r = L.liquidity(v["reserves"], v["encumbered"], v["liq_min"], v["deposits"], v["leak"]); r2 = L.liquidity(v["reserves"], v["encumbered"], v["liq_min"], v["deposits_high"], v["leak"])
t("T1 liquidity: signed raw, free, capacity (V1)", cl(r["raw"], v["raw"]) and cl(r["free"], v["free"]) and cl(r["capacity"], v["capacity"]) and cl(r2["raw"], v["raw_high"]) and cl(r2["free"], v["free_high"]) and cl(r2["capacity"], v["capacity_high"]))
v = V["V2_interbank"]; b = F.new_book()
for s, i, k, x in (("A", "RES", "A", 50.0), ("B", "RES", "A", 50.0), ("A", "DEP", "L", 100.0), ("B", "DEP", "L", 100.0), ("C1", "DEP", "A", 100.0), ("C2", "DEP", "A", 100.0)): F.set_(b, s, i, k, x)
c0 = L.consolidate(b, ["A", "B"]); b2 = F.post(b, L.payment_entries(v["x"], "A", "B", "C1", "C2"), allow_negative=True); c1 = L.consolidate(b2, ["A", "B"])
t("T2 interbank payment cancels in the consolidated FIN (V2)", cl(c1[("RES", "A")] - c0[("RES", "A")], v["consolidated_reserve_change"]) and cl(c1[("DEP", "L")] - c0[("DEP", "L")], v["consolidated_deposit_change"]) and cl(F.get(b2, "A", "RES", "A"), 40) and cl(F.get(b2, "B", "RES", "A"), 60))
b3 = F.post(b, L.payment_entries(v["x"], "A", "GOVB", "C1", "GOV"), allow_negative=True); c2 = L.consolidate(b3, ["A", "B"])
t("T2b payment to a non-FIN payee drains reserves and deposits (V2)", cl(c2[("RES", "A")] - c0[("RES", "A")], v["to_gov_reserve_change"]) and cl(c2[("DEP", "L")] - c0[("DEP", "L")], v["to_gov_deposit_change"]))
v = V["V3_loan"]; b = F.post(F.new_book(), L.loan_entries(v["x"], "A", "C1"), allow_negative=True)
t("T3 a loan creates a loan asset and a deposit; reserves unchanged (V3)", cl(F.get(b, "A", "LOAN", "A"), v["loan"]) and cl(F.get(b, "C1", "DEP", "A"), v["deposit"]) and cl(F.get(b, "A", "RES", "A"), v["reserve_change_inside_fin"]))
b = F.new_book(); F.set_(b, "A", "RES", "A", 100.0); F.set_(b, "A", "DEP", "L", 100.0); F.set_(b, "C1", "DEP", "A", 100.0); b = F.post(b, L.loan_entries(20, "A", "C1"), allow_negative=True)
b = F.post(b, L.payment_entries(20, "A", "OUT", "C1", "GOV"), allow_negative=True)
t("T3b the borrower pays outside the bank: reserves fall by the loan (V3)", cl(F.get(b, "A", "RES", "A"), 100 + v["reserve_change_outside"]))
v = V["V4_boj_lend"]; cp = L.collateral_capacity(v["collateral_face"], v["eligible_share"], v["haircut"], v["pledged"])
t("T4 collateral capacity and secured lending (V4)", cl(cp, v["capacity"]) and cl(L.boj_lend(v["request_high"], v["collateral_face"], v["eligible_share"], v["haircut"], v["pledged"])["approved"], v["approved_high"]) and cl(L.boj_lend(v["request_low"], v["collateral_face"], v["eligible_share"], v["haircut"], v["pledged"])["approved"], v["approved_low"]) and L.boj_lend(80, 200, 0.5, 0.1, 30)["reason"] == "COLLATERAL_LIMIT")
r = L.boj_lend(50, 200, 0.0, 0.1, 0.0); t("T4b no eligible collateral: nothing is lent (no unsecured replenishment) (V4)", cl(r["approved"], v["no_collateral_approved"]) and r["reason"] == "NO_COLLATERAL")
b = F.post(F.new_book(), L.boj_loan_entries(60, "A", "BOJ"), allow_negative=True)
t("T4c BOJ loan: bank reserve asset and borrowing liability, BOJ loan asset and reserve liability booked together", cl(F.get(b, "A", "RES", "A"), 60) and cl(F.get(b, "A", "BOJLOAN", "L"), 60) and cl(F.get(b, "BOJ", "BOJLOAN", "A"), 60) and cl(F.get(b, "BOJ", "RES", "L"), 60))
v = V["V5_pledge"]; reg = L.CollateralRegister(v["holdings"]); reg.pledge(v["first"])
try: reg.pledge(v["second_refused"]); ok = False
except RuntimeError: ok = True
reg.release(v["release"]); reg.pledge(v["second_after_release"])
t("T5 collateral cannot be pledged twice; release frees headroom (V5)", ok and cl(reg.pledged, v["pledged_after"]))
v = V["V6_interest"]; t("T6 interest on borrowing and on reserves (V6)", cl(L.interest(v["borrow"], v["borrow_rate"]), v["cost"]) and cl(L.interest(v["reserve"], v["reserve_rate"]), v["income"]) and cl(L.interest(v["reserve"], v["reserve_rate"]) - L.interest(v["borrow"], v["borrow_rate"]), v["net"]))
b = F.new_book(); F.set_(b, "A", "RES", "A", 5.0); b = F.post(b, L.interest_entries(0.3, "A", "BOJ"), allow_negative=True); t("T6b interest is paid in reserves", cl(F.get(b, "A", "RES", "A"), 4.7))
try: F.post(F.new_book(), L.interest_entries(0.3, "A", "BOJ")); ok = False
except ValueError: ok = True
t("T6c interest above the held reserves refused (no plug)", ok)
v = V["V7_sale"]; b = F.new_book(); F.set_(b, "A", "BOND", "A", 50.0); F.set_(b, "A", "DEP", "L", 100.0); F.set_(b, "HH", "DEP", "A", 100.0); F.set_(b, "A", "RES", "A", 30.0)
b = F.post(b, L.market_sale_entries(v["x"], "A", "HH"), allow_negative=True)
t("T7 sale to a customer lowers bonds and deposits, not reserves; pool gain is liq_min x price (V7)", cl(F.get(b, "A", "BOND", "A"), 50 + v["bond_change"]) and cl(F.get(b, "A", "DEP", "L"), 100 + v["deposit_change"]) and cl(F.get(b, "A", "RES", "A"), 30 + v["reserve_change"]) and cl(L.pool_gain_from_customer_sale(v["x"], v["liq_min"]), v["customer_pool_gain"]))
b = F.new_book(); F.set_(b, "A", "BOND", "A", 50.0); F.set_(b, "B", "RES", "A", 30.0); b = F.post(b, L.market_sale_entries(10, "A", None, buyer_is_customer=False, buyer_bank="B"), allow_negative=True)
t("T7b sale to another bank is settled in reserves and cancels in the consolidated FIN", cl(F.get(b, "A", "RES", "A") + F.get(b, "B", "RES", "A"), 30.0) and cl(F.get(b, "B", "BOND", "A"), 10))
try: F.post(F.new_book(), L.market_sale_entries(10, "A", "HH"))
except ValueError: ok = True
else: ok = False
t("T7c sale without the buyer's funds or the seller's bonds refused", ok)
v = V["V8_repay"]; b = F.post(F.new_book(), L.boj_loan_entries(60, "A", "BOJ"), allow_negative=True); b = F.post(b, L.boj_repay_entries(v["x"], "A", "BOJ"), allow_negative=True)
t("T8 repayment of the BOJ loan reduces reserves and borrowing (V8)", cl(F.get(b, "A", "RES", "A"), 60 + v["reserve_change"]) and cl(F.get(b, "A", "BOJLOAN", "L"), 60 + v["borrow_change"]))
v = V["V9_policy"]; r = L.policy_income_change(v["delta_policy"], v["beta_deposit"], v["deposits"], v["reserves"], v["boj_borrow"])
t("T9 policy-rate step: reserve income, deposit cost, borrowing cost (V9)", cl(r["components"]["reserve_income"], v["reserve_income"]) and cl(r["components"]["deposit_cost"], -v["deposit_cost"]) and cl(r["components"]["borrow_cost"], -v["borrow_cost"]) and cl(r["net"], v["net_income_change"]))
try: L.assert_unique_components(["reserve_income", "deposit_cost", "reserve_income"]); ok = False
except RuntimeError: ok = True
t("T10 duplicate rate component (double counting) rejected", ok)
Q = L.Session(True); Q.trial(2030, {}); a = Q.commit(); Q.trial(2030, {})
try: Q.commit(); d = False
except RuntimeError: d = True
t("T11 trial/commit and duplicate commit rejection", a and d)
Q = L.Session(True); Q.trial(1, 1); Q.discard(); t("T11b discard", Q.committed == {})
Q = L.Session(False); Q.trial(1, 1); t("T11c OFF preserves state", Q.commit() is False and Q.committed == {})
import random; random.seed(20261220); bad = 0
for i in range(500):
    face, es, hc, pl, rq = random.random() * 500, random.random(), random.random() * 0.3, random.random() * 100, random.random() * 300
    r = L.boj_lend(rq, face, es, hc, pl)
    bad += r["approved"] > rq + 1e-12 or r["approved"] < 0 or pl + r["approved"] > face * es * (1 - hc) + 1e-9 and r["approved"] > 1e-12
    lq = L.liquidity(random.random() * 300, random.random() * 20, 0.13, random.random() * 2000, 0.05); bad += lq["free"] < 0 or lq["capacity"] < 0
t("T12 500 random cases: lending never exceeds request or collateral headroom; free liquidity and capacity are non-negative", bad == 0, f"violations {bad}")
with open(os.path.join(HERE, "..", "Results", "Test_Results.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["test", "status", "detail"]); w.writerows(R)
print("TOTAL", len(R), "PASS", sum(r[1] == "PASS" for r in R), "FAIL", sum(r[1] == "FAIL" for r in R))
