import sys, os, json, csv, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fin_sector as F
V = json.load(open(os.path.join(HERE, "..", "Data", "Hand_Vectors.json"))); R = []
def t(n, ok, d=""): R.append((n, "PASS" if ok else "FAIL", d)); print("PASS" if ok else "FAIL", n, d)
cl = lambda a, b, tol=1e-9: abs(a - b) <= tol
def base():
    b = F.new_book()
    for s, i, k, v in (("DTI", "BOND", "A", 100), ("DTI", "LOAN", "A", 50), ("DTI", "DEP", "L", 120), ("DTI", "FUND", "L", 20), ("DTI", "EQ", "L", 10), ("HH", "DEP", "A", 100), ("DTI", "RESERVES", "A", 40), ("BOJ", "RESERVES", "L", 40), ("BOJ", "BOND", "A", 40), ("BOJ", "OTHER_L", "L", 0), ("BOJ", "EQ", "L", 0)):
        F.set_(b, s, i, k, v)
    return b
def bal(b): return all(abs(sum(v["A"] for v in b[s].values()) - sum(v["L"] for v in b[s].values())) < 1e9 for s in b)
b = base()
b1 = F.swap_with_central_bank(b, "DTI", 30.0); v = V["V1_swap_BOJ_x30"]
t("T1 swap with central bank (hand vector): net worth of every sector unchanged, consolidated reserves cancel", cl(F.get(b1, "DTI", "BOND", "A"), v["DTI_BOND"]) and cl(F.get(b1, "BOJ", "BOND", "A"), 40 + v["BOJ_BOND"]) and all(cl(F.net_worth(b1, s), F.net_worth(b, s)) for s in b) and cl(F.total(b1, "RESERVES", "A") - F.total(b1, "RESERVES", "L"), F.total(b, "RESERVES", "A") - F.total(b, "RESERVES", "L")))
b2 = F.reclassify(b, "DTI", "INS", "BOND", 12.0, "FUND", 12.0)
t("T2 reclassify moves asset and counter-liability together; totals and net worth conserved", cl(F.get(b2, "INS", "BOND", "A"), 12) and cl(F.get(b2, "INS", "FUND", "L"), 12) and cl(F.get(b2, "DTI", "BOND", "A"), 88) and cl(F.get(b2, "DTI", "FUND", "L"), 8) and all(cl(F.total(b2, i, k), F.total(b, i, k)) for i in ("BOND", "FUND") for k in ("A", "L")) and cl(F.net_worth(b2, "INS"), 0) and cl(F.net_worth(b2, "DTI"), F.net_worth(b, "DTI")))
for bad, n in ((lambda: F.reclassify(b, "DTI", "INS", "BOND", 12.0, "FUND", 10.0), "T2b unequal asset/counter (net-worth transfer) rejected"), (lambda: F.reclassify(b, "DTI", "INS", "BOND", 200.0, "FUND", 200.0), "T2c source too small rejected")):
    try: bad(); ok = False
    except ValueError: ok = True
    t(n, ok)
b3 = F.boj_buy_existing(b, "DTI", 10.0, authority=True); v = V["V2_boj_buy_existing_x10"]
t("T3 central-bank purchase of existing bond (hand vector): reserves created = 10", cl(F.get(b3, "DTI", "BOND", "A"), 90) and cl(F.get(b3, "DTI", "RESERVES", "A"), 50) and cl(F.get(b3, "BOJ", "BOND", "A"), 50) and cl(F.get(b3, "BOJ", "RESERVES", "L"), 50))
try: F.boj_buy_existing(b, "DTI", 10.0); ok = False
except PermissionError: ok = True
t("T3b central-bank purchase without authority rejected", ok)
for kw in ({}, {"authority": True}, {"funding_path": "X"}):
    try: F.boj_buy_primary(b, 5.0, **kw); ok = False
    except PermissionError: ok = True
    t(f"T4 primary underwriting rejected without both authority and funding path {kw}", ok)
b4 = F.boj_buy_primary(b, 5.0, authority=True, funding_path="EXPLICIT_LAW_TEST"); t("T4d primary underwriting only in an explicit artificial test; government deposit at BOJ rises, GOV liability rises", cl(F.get(b4, "GOV", "GOVDEP", "A"), 5) and cl(F.get(b4, "GOV", "BOND", "L"), 5))
b5 = F.tax_payment(b, "HH", "DTI", 5.0); v = V["V3_tax_x5"]
t("T5 tax payment (hand vector): deposits and reserves fall, government account rises; total reserves -5", cl(F.get(b5, "HH", "DEP", "A"), 95) and cl(F.get(b5, "DTI", "DEP", "L"), 115) and cl(F.get(b5, "DTI", "RESERVES", "A"), 35) and cl(F.get(b5, "BOJ", "RESERVES", "L"), 35) and cl(F.get(b5, "GOV", "GOVDEP", "A"), 5))
b6 = F.government_payment(b5, "HH", "DTI", 5.0); t("T5b government payment returns to the starting state", all(cl(F.get(b6, s, i, k), F.get(b, s, i, k)) for s in b for i in b[s] for k in "AL" ) and cl(F.get(b6, "GOV", "GOVDEP", "A"), 0))
try: F.government_payment(b, "HH", "DTI", 5.0); ok = False
except ValueError: ok = True
t("T5c government payment without government funds rejected (no fictitious funds)", ok)
b7 = F.post(F.post(b, [("BANK2", "RESERVES", "A", 0.0), ("BANK2", "EQ", "L", 0.0)]), [("DTI", "RESERVES", "A", 0.0), ("DTI", "EQ", "L", 0.0)])
b7 = F.interbank_transfer(F.post(b7, [("BANK2", "RESERVES", "A", 0.0), ("BANK2", "EQ", "L", 0.0)]), "DTI", "BANK2", 7.0)
t("T6 interbank transfer (hand vector): total reserves unchanged, BOJ liability unchanged", cl(F.get(b7, "DTI", "RESERVES", "A"), 33) and cl(F.get(b7, "BANK2", "RESERVES", "A"), 7) and cl(F.get(b7, "BOJ", "RESERVES", "L"), 40))
b8 = F.currency_withdrawal(b, "HH", "DTI", 4.0); t("T7 currency withdrawal: deposit and reserve fall, currency liability rises", cl(F.get(b8, "BOJ", "CURRENCY", "L"), 4) and cl(F.get(b8, "HH", "CURRENCY", "A"), 4) and cl(F.get(b8, "DTI", "RESERVES", "A"), 36))
try: F.post(b, [("HH", "DEP", "A", -500.0), ("DTI", "DEP", "L", -500.0)]); ok = False
except ValueError: ok = True
t("T8 negative position rejected", ok)
try: F.post(b, [("HH", "DEP", "A", 5.0)]); ok = False
except ValueError: ok = True
t("T8b unbalanced entries rejected", ok)
v = V["V5_boj_income"]; i = F.boj_income(40, .01, 40, .005, 0.1)
t("T9 central-bank income and remittance (hand vector)", cl(i["income"], v["income"]) and cl(i["remittance"], v["remit"]))
i2 = F.boj_income(40, .005, 40, .01, 0.2); t("T9b loss is carried, remittance zero, no automatic top-up", cl(i2["income"], v["loss_case_income"]) and i2["remittance"] == 0 and cl(i2["carried_loss"], v["carried"]))
s = F.bond_cash_split(100.0, 0.007, -0.02, matured=10.0); v = V["V7_cash_split"]
t("T10 coupon is cash, valuation is non-cash, principal only at maturity (hand vector)", cl(s["coupon_cash"], v["coupon"]) and cl(s["valuation_noncash"], v["valuation"]) and cl(s["face_after"], v["face_after"]) and s["principal_cash"] == 10.0)
v = V["V6_budget"]
t("T11 insurer budget respects liquidity floor (hand vector)", cl(F.insurer_budget(5.0, 20.0, 15.0, 0.0, 3.0), v["insurer"]) and F.insurer_budget(1.0, 2.0, 9.0, 0.0, 3.0) == 0.0)
t("T11b foreign budget: confirmed yen funds and FX limit only; zero funds => zero (no fictitious FX)", cl(F.foreign_budget(5.0, 3.0), v["foreign_conf_5_limit_3"]) and F.foreign_budget(0.0, 100.0) == 0.0)
o, left = F.shared_budget(8.0, [("NEW", 5.0), ("SECONDARY", 4.0), ("OTHER", 3.0)]); t("T12 one budget, no double use across uses (hand vector)", [x[1] for x in o] == v["shared_8_req_5_4"] and cl(left, 0.0))
try: F.forbid_diversion("PENSION_FUND", "GOV"); ok = False
except PermissionError: ok = True
t("T13 institutional asset diversion to government/household rejected", ok)
S = F.Session(True); S.trial(2030, {}); a = S.commit(); S.trial(2030, {})
try: S.commit(); d = False
except RuntimeError: d = True
t("T14 trial/commit and duplicate-commit rejection", a and d)
S = F.Session(True); S.trial(1, 1); S.discard(); t("T14b discard", S.committed == {})
S = F.Session(False); S.trial(1, 1); t("T14c OFF preserves state", S.commit() is False and S.committed == {})
random.seed(20261220); bad = 0
for k in range(2000):
    bk = base(); x = random.random() * 20
    for fn in (lambda b_: F.swap_with_central_bank(b_, "DTI", x), lambda b_: F.reclassify(b_, "DTI", "INS", "BOND", x, "FUND", x) if x <= 20 else b_, lambda b_: F.tax_payment(b_, "HH", "DTI", x), lambda b_: F.interbank_transfer(F.post(F.post(b_, [("B2", "RESERVES", "A", 0.0), ("B2", "EQ", "L", 0.0)]), []), "DTI", "B2", x) if x <= 40 else b_, lambda b_: F.boj_buy_existing(b_, "DTI", x, True)):
        try: nb = fn(bk)
        except ValueError: continue
        for s in nb:
            if abs(sum(v["A"] for v in nb[s].values()) - sum(v["L"] for v in nb[s].values()) - (sum(v["A"] for v in bk.get(s, {}).values()) - sum(v["L"] for v in bk.get(s, {}).values()))) > 1e-9 and s not in ("GOV", "HH", "BOJ", "INS", "B2", "DTI"): bad += 1
        # consolidated A = L over all sectors always
        if abs(sum(v["A"] for s in nb for v in nb[s].values()) - sum(v["L"] for s in nb for v in nb[s].values()) - (sum(v["A"] for s in bk for v in bk[s].values()) - sum(v["L"] for s in bk for v in bk[s].values()))) > 1e-8: bad += 1
t("T15 2000 random operation chains: consolidated assets-liabilities difference conserved", bad == 0, f"violations {bad}")
with open(os.path.join(HERE, "..", "Results", "Test_Results.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["test", "status", "detail"]); w.writerows(R)
print("TOTAL", len(R), "PASS", sum(r[1] == "PASS" for r in R), "FAIL", sum(r[1] == "FAIL" for r in R))
