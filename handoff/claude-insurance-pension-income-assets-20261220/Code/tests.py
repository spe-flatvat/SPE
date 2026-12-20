import sys, os, json, csv
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fin_sector as F, ins_pension as P
V = json.load(open(os.path.join(HERE, "..", "Data", "Hand_Vectors.json"))); R = []
def t(n, ok, d=""): R.append((n, "PASS" if ok else "FAIL", d)); print("PASS" if ok else "FAIL", n, d)
cl = lambda a, b, tol=1e-9: abs(a - b) <= tol
v = V["V1_year_surplus"]; r = P.year_liquidity(v["liquid_open"], v["premium"], v["benefit_due"], v["admin"], v["coupon"], v["floor"])
t("T1 year with surplus (hand vector V1)", all(cl(r[k], v[k]) for k in ("benefit_paid", "admin_paid", "unpaid_benefit", "unpaid_admin", "liquid_after_payments", "investable")))
v = V["V2_year_shortfall"]; r = P.year_liquidity(v["liquid_open"], v["premium"], v["benefit_due"], v["admin"], v["coupon"], v["floor"])
t("T2 shortfall: unpaid benefit/admin retained, no investment, no credit (V2)", all(cl(r[k], v[k]) for k in ("benefit_paid", "admin_paid", "unpaid_benefit", "unpaid_admin", "investable")))
v = V["V3_pension_adjustment"]; t("T3 pension-entitlement adjustment = net contributions - benefits (V3, observed FY2024 values)", cl(P.pension_entitlement_adjustment(v["net_contributions"], v["benefits"]), v["adjustment"], 1e-12))
t("T3b adjustment and reserve change are non-cash; premium/benefit/coupon are cash", not P.is_cash("PENSION_ENTITLEMENT_ADJ") and not P.is_cash("VALUATION") and not P.is_cash("ATTRIBUTED_INCOME") and P.is_cash("PREMIUM_HH") and P.is_cash("BENEFIT") and P.is_cash("COUPON_CASH"))
try: P.is_cash("X"); ok = False
except ValueError: ok = True
t("T3c unknown flow kind rejected", ok)
v = V["V4_shared_budget"]; a, left = P.allocate(v["investable"], [("NEW", v["requests"][0]), ("EXISTING", v["requests"][1])]); t("T4 one budget, no double use (V4)", a == v["allocated"] and cl(left, v["left"]))
v = V["V5_sale"]; t("T5 sale only with a buyer and a settlement path (V5)", cl(P.sell_holding(v["holding"], v["buyer_budget"], True), v["with_settlement"]) and P.sell_holding(10, 4, False) == 0 and P.sell_holding(10, 0, True) == 0)
v = V["V6_reserve_identity"]; t("T6 reserve change identity (V6)", cl(P.reserve_change(v["premium"], v["attributed_income"], v["benefit_due"]), v["reserve_change"]))
reg = P.FlowRegister(); reg.register(("PREMIUM", 2030), "INS_PREMIUM", 10.0)
try: reg.register(("PREMIUM", 2030), "HOUSEHOLD_INCOME", 10.0); ok = False
except RuntimeError: ok = True
t("T7 same item entering a second channel (household income / employer burden / government) is rejected", ok)
try: P.forbid_bank_credit(5.0); ok = False
except PermissionError: ok = True
t("T8 automatic bank credit for insurer rejected", ok)
try: F.forbid_diversion("PENSION_FUND", "GOV"); ok = False
except PermissionError: ok = True
t("T9 institutional-asset diversion rejected", ok)
def base():
    b = F.new_book()
    for s, i, k, x in (("HH", "DEP", "A", 100), ("INS", "BOND", "A", 50), ("INS", "FUND", "L", 50), ("INS", "CUSTODY", "A", 5), ("BANK", "CUSTODY", "L", 5), ("BANK", "DEP", "L", 100), ("GOV", "DEP", "A", 0), ("GOV", "BOND", "L", 0), ("INS", "EQ", "L", 20), ("INS", "DEP", "A", 20), ("HH", "FUND", "A", 50)):
        F.set_(b, s, i, k, x)
    return b
b = base(); v = V["V8_premium_benefit_entries"]; b1 = F.post(b, P.premium_entries(v["x"]))
t("T10 premium: HH deposit -> insurer deposit, policy claim and reserve +, balanced (V8)", cl(F.get(b1, "HH", "DEP", "A"), v["HH_DEP_after_premium"]) and cl(F.get(b1, "INS", "DEP", "A"), 20 + v["INS_DEP"]) and cl(F.get(b1, "HH", "FUND", "A"), 50 + v["HH_FUND"]) and cl(F.get(b1, "INS", "FUND", "L"), 50 + v["INS_FUND_L"]))
b2 = F.post(b1, P.benefit_entries(10.0)); t("T10b benefit reverses premium", all(cl(F.get(b2, s, i, k), F.get(b, s, i, k)) for s in b for i in b[s] for k in "AL"))
try: F.post(b, P.benefit_entries(500.0)); ok = False
except ValueError: ok = True
t("T10c benefit larger than insurer cash/reserve rejected (negative position, no credit)", ok)
v = V["V7_purchase_entries"]; b3 = F.post(b, P.purchase_from_custody_entries(v["x"]))
t("T11 purchase of a new issue from the custody claim: existing claim moves, no reserve/deposit creation in total (V7)", cl(F.get(b3, "INS", "BOND", "A"), 50 + v["INS_BOND"]) and cl(F.get(b3, "INS", "CUSTODY", "A"), 5 + v["INS_CUSTODY_change"]) and cl(F.get(b3, "BANK", "CUSTODY", "L"), 5 + v["BANK_CUSTODY_L_change"]) and cl(F.get(b3, "BANK", "DEP", "L"), 100 + v["BANK_DEP_L_change"]) and cl(F.get(b3, "GOV", "DEP", "A"), v["GOV_DEP"]) and cl(F.get(b3, "GOV", "BOND", "L"), v["GOV_BOND_L"]) and cl(F.total(b3, "CUSTODY", "L") + F.total(b3, "DEP", "L"), F.total(b, "CUSTODY", "L") + F.total(b, "DEP", "L")))
try: F.post(b, P.purchase_from_custody_entries(9.0)); ok = False
except ValueError: ok = True
t("T11b purchase larger than the custody claim rejected", ok)
b4 = F.post(b, P.attributed_income_entries(3.0)); t("T12 attributed investment income is non-cash: no deposit/custody change", cl(F.get(b4, "HH", "DEP", "A"), 100) and cl(F.get(b4, "INS", "FUND", "L"), 53) and cl(F.get(b4, "HH", "FUND", "A"), 53))
v = V["V9_valuation"]
b5 = F.new_book(); F.set_(b5, "INS", "BOND", "A", 100); F.set_(b5, "INS", "EQ", "L", 20); F.set_(b5, "INS", "DEP", "A", 0); F.set_(b5, "INS", "FUND", "L", 80); F.set_(b5, "INS", "CUSTODY", "A", 0)
b6 = F.post(b5, P.valuation_entries(v["valuation"]), allow_negative=True)
t("T13 valuation loss is non-cash: bond value and own funds only (V9)", cl(F.get(b6, "INS", "BOND", "A"), v["bond_after"]) and cl(F.get(b6, "INS", "EQ", "L"), v["equity_after"]) and cl(F.get(b6, "INS", "DEP", "A"), v["cash_change"]))
S = P.Session(True); S.trial(2030, {}); a = S.commit(); S.trial(2030, {})
try: S.commit(); d = False
except RuntimeError: d = True
t("T14 trial/commit and duplicate commit rejection", a and d)
S = P.Session(True); S.trial(1, 1); S.discard(); t("T14b discard", S.committed == {})
S = P.Session(False); S.trial(1, 1); t("T14c OFF preserves state", S.commit() is False and S.committed == {})
# opening/closing continuity over a random chain of premium/benefit/purchase years
import random; random.seed(20261220); bad = 0
for k in range(500):
    bk = base(); tot0 = sum(x["A"] - x["L"] for s in bk.values() for x in s.values())
    for y in range(5):
        x = random.random() * 5
        try: bk = F.post(bk, P.premium_entries(x)); bk = F.post(bk, P.benefit_entries(random.random() * x))
        except ValueError: pass
        try: bk = F.post(bk, P.purchase_from_custody_entries(random.random() * 2))
        except ValueError: pass
    if abs(sum(x["A"] - x["L"] for s in bk.values() for x in s.values()) - tot0) > 1e-9: bad += 1
    if abs(F.total(bk, "FUND", "A") - F.total(bk, "FUND", "L")) > 1e-9: bad += 1
t("T15 500 random 5-year chains: consolidated continuity and policy-claim asset=liability", bad == 0, f"violations {bad}")
with open(os.path.join(HERE, "..", "Results", "Test_Results.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["test", "status", "detail"]); w.writerows(R)
print("TOTAL", len(R), "PASS", sum(r[1] == "PASS" for r in R), "FAIL", sum(r[1] == "FAIL" for r in R))
