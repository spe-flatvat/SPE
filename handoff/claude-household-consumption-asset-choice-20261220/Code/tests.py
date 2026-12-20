import sys, os, json, csv
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fin_sector as F, household as H
V = json.load(open(os.path.join(HERE, "..", "Data", "Hand_Vectors.json"))); R = []
def t(n, ok, d=""): R.append((n, "PASS" if ok else "FAIL", d)); print("PASS" if ok else "FAIL", n, d)
cl = lambda a, b, tol=1e-9: abs(a - b) <= tol
v = V["V1_permanent_income"]; t("T1 permanent income (V1)", cl(H.permanent_income(v["history_recent_first"], v["weights"]), v["expected"]))
t("T1b short history renormalised", cl(H.permanent_income([100], [0.5, 0.3, 0.2]), 100.0))
v = V["V2_funds_split"]; s = H.funds_split(v["deposits"], v["desired_consumption"], v["living_months"], v["precaution_factor"])
t("T2 living / precaution / investable split (V2)", cl(s["living"], v["living"]) and cl(s["precaution"], v["precaution"]) and cl(s["investable"], v["investable"]) and cl(sum(s.values()), v["deposits"]))
s = H.funds_split(v["low_deposits"], v["desired_consumption"], v["living_months"], v["precaution_factor"])
t("T2b low deposits: the floor never exceeds deposits (no funds created)", cl(s["living"], v["low_living"]) and cl(s["precaution"], v["low_precaution"]) and cl(s["investable"], v["low_investable"]))
v = V["V3_finite_withdrawal"]; r = H.consume_with_withdrawal(v["target"], v["cash_income"], v["pools"])
t("T3 finite withdrawal in pool order (V3)", cl(r["financed"], v["financed"]) and cl(r["unmet"], v["unmet"]) and all(cl(r["draws"].get(k, 0), x) for k, x in v["draws"].items()))
v = V["V4_zero_assets"]; r = H.consume_with_withdrawal(v["target"], v["cash_income"], v["pools"]); t("T4 no assets: consumption cut, nothing created (V4)", cl(r["financed"], v["financed"]) and cl(r["unmet"], v["unmet"]))
v = V["V5_bond_sale"]; r = H.bond_sale(v["wanted"], v["holdings"], v["buyer_cash"], v["price"])
t("T5 sale limited by the confirmed buyer's cash (V5)", cl(r["executed"], v["executed"]) and r["reason"] == v["reason"])
t("T5b no buyer: nothing sold", H.bond_sale(10, 6, 0, 1.0) == dict(executed=0.0, reason=v["no_buyer_reason"]))
t("T5c holdings limit", H.bond_sale(10, 3, 100, 1.0)["reason"] == v["holdings_limit_reason"] and cl(H.bond_sale(10, 3, 100, 1.0)["executed"], 3))
v = V["V6_asset_score"]; d = H.asset_score(v["deposit_rate"], v["tax"], 0.0, 0.0); b = H.asset_score(v["bond_yield"], v["tax"], v["exp_loss"], v["bond_liquidity_cost"])
t("T6 net expected return (V6)", cl(d, v["deposit_net"]) and cl(b, v["bond_net"]) and H.prefer_bond(d, b, v["hurdle_low"]) and not H.prefer_bond(d, b, v["hurdle_high"]))
v = V["V7_purchase_pipeline"]; r = H.bond_purchase(v["wish"], v["issuance_room"], v["deposits"], v["investable"])
t("T7 purchase wish / approval / execution separate; issuance room not bypassed (V7)", cl(r["approved"], v["approved"]) and cl(r["executed"], v["executed"]) and cl(H.bond_purchase(40, 0, 100, 55)["approved"], v["zero_room_approved"]))
v = V["V8_cash_income"]; k = {x: v[x] for x in v if x not in ("cash_income",)}
t("T8 in-kind, imputed rent, unpaid accrual, valuation gain are not cash (V8)", cl(H.cash_income(k), v["cash_income"]))
try: H.cash_income({"mystery": 1.0}); ok = False
except ValueError: ok = True
t("T8b unknown income kind refused", ok)
v = V["V9_entries"]; b = F.new_book(); F.set_(b, "HH", "DEP", "A", 100.0); F.set_(b, "HH", "BOND", "A", 20.0); F.set_(b, "BUYER", "DEP", "A", 50.0)
b = F.post(b, H.consume_entries(v["consume"], "HH", "NFC"), allow_negative=True); b = F.post(b, H.buy_entries(v["buy"], "HH", "GOV"), allow_negative=True); b = F.post(b, H.sell_entries(v["sell"], "HH", "BUYER"), allow_negative=True)
t("T9 consumption / purchase / sale entries are paired (V9)", cl(F.get(b, "HH", "DEP", "A"), 100 - 5 - 7 + 3) and cl(F.get(b, "HH", "BOND", "A"), 20 + 7 - 3) and cl(F.get(b, "BUYER", "DEP", "A"), 47) and cl(F.get(b, "BUYER", "BOND", "A"), 3) and cl(F.get(b, "NFC", "DEP", "A"), 5) and cl(F.get(b, "GOV", "DEP", "A"), 7))
try: F.post(F.new_book(), H.consume_entries(5, "HH", "NFC")); ok = False
except ValueError: ok = True
t("T9b spending above the held deposit refused by the ledger", ok)
v = V["V10_debt_before_consumption"]; r = H.consume_with_withdrawal(v["target"], v["cash"], v["pools"], debt_service=v["debt_service"])
t("T10 contractual debt service first, then consumption (V10)", cl(r["financed"], v["financed"]) and cl(r["unmet"], v["unmet"]) and cl(r["debt_paid"], v["debt_paid"]))
try: H.assert_unique(["market", "owner", "market"]); ok = False
except RuntimeError: ok = True
t("T11 duplicate consumption line (double count) rejected", ok)
Q = H.Session(True); Q.trial(2030, {}); a = Q.commit(); Q.trial(2030, {})
try: Q.commit(); d2 = False
except RuntimeError: d2 = True
t("T12 trial/commit and duplicate commit rejection", a and d2)
Q = H.Session(True); Q.trial(1, 1); Q.discard(); t("T12b discard", Q.committed == {})
Q = H.Session(False); Q.trial(1, 1); t("T12c OFF preserves state", Q.commit() is False and Q.committed == {})
import random; random.seed(20261220); bad = 0
for i in range(500):
    tgt = random.random() * 100; inc = random.random() * 100; pools = [(n, random.random() * 20) for n in "abc"]; ds = random.random() * 30
    r = H.consume_with_withdrawal(tgt, inc, pools, ds); tot = inc + sum(a for _, a in pools)
    if r["financed"] + r["debt_paid"] > tot + 1e-9 or r["financed"] > tgt + 1e-12 or abs(r["financed"] + r["unmet"] - tgt) > 1e-9 or any(r["draws"].get(n, 0) > a + 1e-9 for n, a in pools): bad += 1
t("T13 500 random cases: outflows never exceed cash income plus pools; financed + unmet = target", bad == 0, f"violations {bad}")
with open(os.path.join(HERE, "..", "Results", "Test_Results.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["test", "status", "detail"]); w.writerows(R)
print("TOTAL", len(R), "PASS", sum(r[1] == "PASS" for r in R), "FAIL", sum(r[1] == "FAIL" for r in R))
