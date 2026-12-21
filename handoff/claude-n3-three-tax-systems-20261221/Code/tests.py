"""Hand-vector tests.  Expected values were derived BY HAND and written before n3_tax.py was first executed."""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import n3_tax as N
res = []
def ok(name, cond, detail=""): res.append((name, bool(cond), detail))
def near(a, b, t=1e-9): return a is not None and abs(a - b) <= t
def raises(f, *a, **k):
    try: f(*a, **k)
    except (ValueError, RuntimeError, KeyError): return True
    return False
# V1 rates (formal 4.1): wage/business 30, financial 20, inheritance/gift 40; boundary at 0
ok("V1a wage 100 -> 30", near(N.line_tax("WAGE", 100), 30)); ok("V1b business 50 -> 15", near(N.line_tax("BUSINESS", 50), 15))
ok("V1c financial 100 -> 20", near(N.line_tax("FIN", 100), 20)); ok("V1d base 0 -> 0", near(N.line_tax("WAGE", 0), 0))
ok("V1e unknown line rejected", raises(N.line_tax, "XX", 1)); ok("V1f unidentified base -> None (not 0)", N.line_tax("WAGE", None) is None)
# V2 loss: floored at zero per line, no cross-line offset, no refund
r = N.n3_income_tax({"wages": 100.0, "mixed_income": -10.0})
ok("V2a wage 100 + business -10 -> 30 (not 27, no refund)", near(r["total"], 30) and near(r["tax"]["BUSINESS"], 0))
# V3 classification
ok("V3a interest->FIN", N.classify("interest_received") == "FIN"); ok("V3b imputed insurance income excluded", N.classify("insurance_policyholder_income").startswith("EXCLUDED"))
ok("V3c unknown item rejected", raises(N.classify, "mystery")); ok("V3d rent unclassified", N.classify("rent_received") == "UNCLASSIFIED")
ok("V3e principal/valuation/imputed/asset-transfer cannot be taxed", all(raises(N.reject_taxable, n) for n in ("principal", "unrealised_gains", "owner_occupied_surplus", "inheritance_gift", "retained_corporate_profit")))
ok("V3f wages can be taxed", N.reject_taxable("wages") == "WAGE")
# V4 base formation: wages 100, mixed 10, interest 5, dividends 15, realised gains None, imputed insurance 9, owner-occ 25, rent 3
it = {"wages": 100.0, "mixed_income": 10.0, "interest_received": 5.0, "dividends": 15.0, "realised_gains": None, "insurance_policyholder_income": 9.0, "owner_occupied_surplus": 25.0, "rent_received": 3.0}
pb = N.personal_base(it)
ok("V4a bases 100/10/20", near(pb["base"]["WAGE"], 100) and near(pb["base"]["BUSINESS"], 10) and near(pb["base"]["FIN"], 20))
ok("V4b realised gains carried as unidentified (not zero)", pb["unidentified"]["FIN"] == ["realised_gains"])
ok("V4c rent reported unclassified 3, excluded 34", near(pb["unclassified"]["rent_received"], 3) and near(sum(pb["excluded"].values()), 34))
r = N.n3_income_tax(it)
ok("V4d tax 30+3+4 = 37", near(r["total"], 37) and r["unidentified"]["FIN"] == ["realised_gains"])
# V5 phase-in 2027..2032
ok("V5 phase", N.phase(2026, 2027, 2032) == 0 and near(N.phase(2027, 2027, 2032), 1/6) and near(N.phase(2029, 2027, 2032), .5) and N.phase(2032, 2027, 2032) == 1 and N.phase(2040, 2027, 2032) == 1 and raises(N.phase, 2030, 2032, 2027))
# V6 replacement vs coexistence
ok("V6a REPLACE 60-35 = +25", near(N.replacement(35, 60, "REPLACE"), 25)); ok("V6b COEXIST = +60", near(N.replacement(35, 60, "COEXIST"), 60))
ok("V6c REPLACE with unidentified existing -> None", N.replacement(None, 60, "REPLACE") is None and raises(N.replacement, 1, 1, "X"))
# V7 coverage
ok("V7a coverage .5 -> 15", near(N.line_tax("WAGE", 100, .5), 15)); ok("V7b coverage >1 rejected", raises(N.line_tax, "WAGE", 100, 1.2))
# V8 settlement: old first, shortage -> unpaid, no plug
s = N.settle(5, 20, 15)
ok("V8a room 15: old 5, new 10, unpaid 10, arrears 10", near(s["cash_old"], 5) and near(s["cash_new"], 10) and near(s["unpaid_new"], 10) and near(s["arrears_close"], 10))
s = N.settle(5, 20, 3)
ok("V8b room 3: old 3, new 0, arrears 22", near(s["cash_old"], 3) and near(s["cash_new"], 0) and near(s["arrears_close"], 22))
ok("V8c negative rejected", raises(N.settle, -1, 1, 1))
# V9 inheritance: transfer, no income, gift credit (no double count)
t = N.inheritance_tax(100.0); a = N.asset_transfer(100.0, t)
ok("V9a 40% of 100 = 40; heirs 60; GDP effect 0; income created 0", near(t, 40) and near(a["heirs_net"], 60) and a["gdp_effect"] == 0 and a["income_created"] == 0)
ok("V9b gift tax 8 already paid on a 20 gift inside base 100 -> 32", near(N.inheritance_tax(100.0, 8.0), 32))
ok("V9c credit above tax -> 0 (no refund)", near(N.inheritance_tax(10.0, 8.0), 0)); ok("V9d tax above estate rejected", raises(N.asset_transfer, 10.0, 11.0))
ok("V9e unidentified base -> None", N.inheritance_tax(None) is None and N.asset_transfer(10.0, None) is None)
# V10 journal balance
j = N.journal("wage_n3", 7.0)
ok("V10 journal balanced, deposit moves HH->GOV", near(sum(a if d == "DR" else -a for _, d, a in j), 0) and ("HH.deposit", "CR", 7.0) in j and ("GOV.deposit", "DR", 7.0) in j and raises(N.journal, "x", -1))
# V11 trial/commit/discard, duplicates
L = N.Ledger(); tr = L.trial(); tr.accrue(2030, "WAGE", "w1", 10.0); tr.discard()
ok("V11a discard leaves ledger empty", L.committed == {} and L.years == set())
tr = L.trial(); tr.accrue(2030, "WAGE", "w1", 10.0); tr.accrue(2030, "FIN", "f1", 2.0)
ok("V11b duplicate source in a trial rejected", raises(tr.accrue, 2030, "WAGE", "w1", 1.0))
ok("V11c commit returns 12", near(tr.commit(2030), 12) and (2030, "WAGE", "w1") in L.committed)
tr2 = L.trial(); tr2.accrue(2030, "WAGE", "w2", 1.0)
ok("V11d second commit of the same year rejected", raises(tr2.commit, 2030))
tr3 = L.trial(); ok("V11e same source in a later trial rejected", raises(tr3.accrue, 2030, "WAGE", "w1", 1.0)); ok("V11f negative/None amount rejected", raises(tr3.accrue, 2031, "WAGE", "w9", -1.0) and raises(tr3.accrue, 2031, "WAGE", "w9", None))
# V12 OFF regression: phase 0 -> no accrual and no net change
r0 = N.n3_income_tax(it, share=0.0)
ok("V12 OFF: share 0 -> total 0, REPLACE net = -existing only if caller applies; caller passes OFF explicitly", near(r0["total"], 0))
# V13 identified subset: line selection
ok("V13 only FIN line -> 4", near(N.n3_income_tax(it, lines=("FIN",))["total"], 4))
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Results", "Test_Results.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["name", "result", "detail"])
    for n, c, d in res: w.writerow([n, "PASS" if c else "FAIL", d])
bad = [n for n, c, _ in res if not c]
print(f"{len(res)-len(bad)}/{len(res)} PASS"); [print("FAIL", n) for n in bad]
sys.exit(1 if bad else 0)
