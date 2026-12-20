import sys, os, json, csv
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fin_sector as F, ss_funds as S
V = json.load(open(os.path.join(HERE, "..", "Data", "Hand_Vectors.json"))); R = []
def t(n, ok, d=""): R.append((n, "PASS" if ok else "FAIL", d)); print("PASS" if ok else "FAIL", n, d)
cl = lambda a, b, tol=1e-9: abs(a - b) <= tol
v = V["V1_surplus"]; r = S.scheme_year(v["open_dep"], v["open_unpaid"], v["hh"] + v["nfc"] + v["gov_emp"] + v["transfer"] + v["income"], v["benefit_cash"], v["inkind"], v["admin"], v["floor"])
t("T1 year with surplus (V1)", cl(r["paid"], v["paid"]) and cl(r["unpaid_close"], v["unpaid_close"]) and cl(r["dep_close"], v["dep_close"]) and cl(r["investable"], v["investable"]))
v = V["V2_shortfall"]; r = S.scheme_year(v["open_dep"], v["open_unpaid"], v["hh"] + v["nfc"] + v["gov_emp"] + v["transfer"] + v["income"], v["benefit_cash"], 0.0, 0.0)
t("T2 shortfall: unpaid retained, no draw, no borrowing (V2)", cl(r["paid"], v["paid"]) and cl(r["unpaid_close"], v["unpaid_close"]) and cl(r["draw"], v["draw"]) and cl(r["dep_close"], v["dep_close"]))
v3 = V["V3_conditional_draw"]; r = S.scheme_year(v["open_dep"], v["open_unpaid"], 57.0, v["benefit_cash"], 0.0, 0.0, 0.0, v3["reserve_usable"], v3["buyer_budget"])
t("T3 conditional reserve draw limited by usable reserve and finite buyer (V3)", cl(r["draw"], v3["draw"]) and cl(r["unpaid_close"], v3["unpaid_close"]) and cl(r["reserve_close"], v3["reserve_close"]))
r = S.scheme_year(0, 0.5, 57.0, 58.5, 0, 0, 0, 10.0, 0.0); t("T3b usable reserve but no buyer: no draw", r["draw"] == 0 and cl(r["unpaid_close"], 2.0))
r = S.scheme_year(0, 0.5, 57.0, 58.5, 0, 0, 0, 0.0, 5.0); t("T3c buyer but reserve not confirmed usable (default 0): no draw", r["draw"] == 0)
try: S.forbid_cross_scheme("MED", "PEN"); ok = False
except PermissionError: ok = True
t("T4 cross-scheme diversion (MED -> PEN) rejected; same scheme allowed", ok and S.forbid_cross_scheme("PEN", "PEN"))
try: F.forbid_diversion("SOCIAL_SECURITY_FUND", "HH"); ok = False
except PermissionError: ok = True
t("T4b social-security fund to household/government free use rejected", ok)
v = V["V5_household_cash"]; t("T5 only cash benefits are household cash income (V5)", cl(S.household_cash_income([tuple(x) for x in v["items"][:1]]), v["household_cash"]))
try: S.household_cash_income([tuple(x) for x in v["items"]]); ok = False
except PermissionError: ok = True
t("T5b in-kind benefit passed as household cash is rejected", ok)
reg = S.AssetRegister(); reg.register("RES-PEN", "PEN", manager="GPIF", amount=260.08)
try: reg.register("RES-PEN", "GPIF"); ok = False
except RuntimeError: ok = True
t("T6 entrusted asset cannot be registered again under the manager", ok and reg.register("RES-MED", "MED"))
fr = S.FlowRegister(); fr.register(("CONTRIB", 2030, "PEN", "HH"), "SCHEME_INCOME", 24.0)
try: fr.register(("CONTRIB", 2030, "PEN", "HH"), "HOUSEHOLD_DISPOSABLE_DEDUCTION_AGAIN", 24.0); ok = False
except RuntimeError: ok = True
t("T7 contribution/transfer cannot be recorded twice", ok)
def base():
    b = F.new_book()
    for s, i, k, x in (("PEN", "RESERVE", "A", 100.0), ("PEN", "DEP", "A", 0.0), ("FIN", "RESERVE", "A", 0.0), ("FIN", "DEP", "A", 10.0), ("HH", "DEP", "A", 100.0), ("GOV", "DEP", "A", 50.0), ("NFC", "DEP", "A", 20.0), ("PEN", "EQ", "L", 100.0), ("FIN", "EQ", "L", 10.0), ("HH", "EQ", "L", 100.0), ("GOV", "EQ", "L", 50.0), ("NFC", "EQ", "L", 20.0)):
        F.set_(b, s, i, k, x)
    return b
v = V["V7_reserve_sale"]; b = F.post(base(), S.reserve_sale_entries(v["x"], "PEN"))
t("T8 reserve sale to a finite buyer (V7): reserve down, scheme deposit up, buyer deposit down", cl(F.get(b, "PEN", "RESERVE", "A"), v["reserve_after"]) and cl(F.get(b, "PEN", "DEP", "A"), v["scheme_dep_after"]) and cl(F.get(b, "FIN", "DEP", "A"), v["buyer_dep_after"]) and cl(F.get(b, "FIN", "RESERVE", "A"), v["buyer_reserve_after"]))
try: F.post(base(), S.reserve_sale_entries(11.0, "PEN")); ok = False
except ValueError: ok = True
t("T8b sale larger than the buyer's confirmed deposit rejected (no fictitious funds)", ok)
b = F.post(F.post(base(), S.contribution_entries(5.0, "HH", "PEN")), S.benefit_entries(5.0, "PEN"))
t("T9 contribution then benefit returns to the start, balanced", all(cl(F.get(b, s, i, k), F.get(base(), s, i, k)) for s in base() for i in base()[s] for k in "AL"))
try: F.post(base(), S.benefit_entries(1.0, "PEN")); ok = False
except ValueError: ok = True
t("T9b benefit from an empty scheme deposit rejected (no automatic borrowing)", ok)
b = F.post(base(), S.transfer_entries(9.0, "PEN")); t("T10 government transfer moves an existing deposit", cl(F.get(b, "GOV", "DEP", "A"), 41) and cl(F.get(b, "PEN", "DEP", "A"), 9))
b = F.post(F.post(base(), S.transfer_entries(9.0, "PEN")), S.inkind_purchase_entries(8.0, "PEN")); t("T11 in-kind purchase pays the producer, not the household", cl(F.get(b, "NFC", "DEP", "A"), 28) and cl(F.get(b, "HH", "DEP", "A"), 100))
v = V["V9_valuation"]; e = S.valuation_effect(v["reserve"], v["valuation"]); t("T12 valuation is non-cash (V9)", e["cash_change"] == 0 and cl(e["reserve_after"], v["reserve_after"]))
t("T12b flow-kind classification", S.is_cash("benefit_cash") and not S.is_cash("valuation") and not S.is_cash("entitlement_change"))
v = V["V10_observed_PEN_identities"]; t("T13 observed FY2024 PEN: contributions = insured + employer + levy; public = state + other public (V10)", cl(v["c_ins"] + v["c_emp"] + v["levy_net"], v["contrib"], 1e-6) and cl(v["state"] + v["oth_pub"], v["public"], 1e-6))
Q = S.Session(True); Q.trial(2030, {}); a = Q.commit(); Q.trial(2030, {})
try: Q.commit(); d = False
except RuntimeError: d = True
t("T14 trial/commit and duplicate commit rejection", a and d)
Q = S.Session(True); Q.trial(1, 1); Q.discard(); t("T14b discard", Q.committed == {})
Q = S.Session(False); Q.trial(1, 1); t("T14c OFF preserves state", Q.commit() is False and Q.committed == {})
import random; random.seed(20261220); bad = 0
for k in range(500):
    bk = base(); tot0 = sum(x["A"] - x["L"] for s in bk.values() for x in s.values())
    for y in range(4):
        x = random.random() * 5
        for ent in (S.contribution_entries(x, "HH", "PEN"), S.transfer_entries(x, "PEN"), S.benefit_entries(x * 0.5, "PEN"), S.inkind_purchase_entries(x * 0.3, "PEN"), S.reserve_sale_entries(x * 0.2, "PEN")):
            try: bk = F.post(bk, ent)
            except ValueError: pass
    if abs(sum(x["A"] - x["L"] for s in bk.values() for x in s.values()) - tot0) > 1e-9: bad += 1
    if F.get(bk, "PEN", "DEP", "A") < -1e-12: bad += 1
t("T15 500 random 4-year chains: consolidated conservation and no negative scheme deposit", bad == 0, f"violations {bad}")
with open(os.path.join(HERE, "..", "Results", "Test_Results.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["test", "status", "detail"]); w.writerows(R)
print("TOTAL", len(R), "PASS", sum(r[1] == "PASS" for r in R), "FAIL", sum(r[1] == "FAIL" for r in R))
