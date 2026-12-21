"""Hand-vector tests.  Expected values were derived BY HAND and written before invest_surplus.py was first executed."""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import invest_surplus as S
res = []
def ok(name, cond, detail=""): res.append((name, bool(cond), detail))
def near(a, b, t=1e-9): return a is not None and abs(a - b) <= t
def raises(f, *a, **k):
    try: f(*a, **k)
    except (ValueError, RuntimeError, KeyError): return True
    return False
ok("V1 convert 110/1.1 = 100; REAL amount and bad price rejected", near(S.convert_nominal_to_real(110, 1.1), 100) and raises(S.convert_nominal_to_real, 100, 1.1, "REAL") and raises(S.convert_nominal_to_real, 100, 0))
r = S.real_formation(100, .8); ok("V2 NATIVE 100/0.8 = 125, spent 100, unspent 0", near(r["formation"], 125) and near(r["spent"], 100) and near(r["unspent"], 0))
r = S.real_formation(100, .8, "CAPPED", real_authorized=110); ok("V3 CAPPED authorised 110: formation 110, spent 88, unspent 12 (stays with firm)", near(r["formation"], 110) and near(r["spent"], 88) and near(r["unspent"], 12))
ok("V4 CAPPED with authorised 200 = native 125", near(S.real_formation(100, .8, "CAPPED", real_authorized=200)["formation"], 125) and raises(S.real_formation, 100, .8, "CAPPED"))
ok("V5 BASE_PRICE 100 / 1.0 = 100 (diagnostic convention); needs base price", near(S.real_formation(100, .8, "BASE_PRICE", base_price=1.0)["formation"], 100) and raises(S.real_formation, 100, .8, "BASE_PRICE"))
a = S.investment_split(128, 133); b = S.investment_split(140, 133)
ok("V6 split 128 vs 133: 128/0/5; 140 vs 133: 133/7/0", near(a["replacement"], 128) and near(a["expansion"], 0) and near(a["shortfall"], 5) and near(b["replacement"], 133) and near(b["expansion"], 7) and near(b["shortfall"], 0))
ok("V7 capital 1000+128-133 = 995; negative capital rejected", near(S.capital_update(1000, 128, 133), 995) and raises(S.capital_update, 1, 0, 5))
ok("V8 investment price: None -> GDP deflator PROXY; 0.9 -> IDENTIFIED", S.price_for_capital(1.2) == (1.2, "PROXY_GDP_DEFLATOR") and S.price_for_capital(1.2, .9) == (.9, "IDENTIFIED") and raises(S.price_for_capital, 0))
e = S.formation_effects(190, 1.9, 200, 2.0)
ok("V9 formation effects: volume -5, price +5, total 0", near(e["volume"], -5) and near(e["price"], 5, 1e-9) and near(e["total"], 0, 1e-9) and S.formation_effects(None, 1, 1, 1) is None)
ok("V10 coverage 128/133", near(S.coverage(128, 133), 0.962406015, 1e-8) and S.coverage(1, 0) is None)
F = S.SurplusFund(); t = F.trial(); t.accrue(2030, "LOCAL", 4.0, "pb_local"); st = t.commit(2030)
ok("V11 accrue LOCAL 4 -> stock 4", near(st["LOCAL"], 4) and near(st["CENTRAL"], 0))
t = F.trial(); t.accrue(2031, "LOCAL", 6.0, "pb_local"); st = t.commit(2031)
ok("V12 carry-forward: 4 + 6 = 10", near(st["LOCAL"], 10))
t = F.trial(); ok("V13 duplicate commit year rejected", raises((lambda: (t.accrue(2031, "LOCAL", 1.0, "x"), t.commit(2031)))))
t = F.trial(); t.accrue(2032, "LOCAL", 5.0, "pb_local"); t.discard(); ok("V14 discard leaves stock 10 and year 2032 uncommitted", near(F.stock["LOCAL"], 10) and 2032 not in F.years)
t = F.trial(); ok("V15 uncovered need cannot be an asset", raises(t.accrue, 2032, "CENTRAL", 3.0, "u", "UNCOVERED"))
ok("V16 automatic use / repayment / cross-scope transfer forbidden; zero use allowed", raises(t.use, "LOCAL", 1.0) and t.use("LOCAL", 0.0) is None)
t.use("LOCAL", 3.0, authorisation="EXPLICIT"); st = t.commit(2032)
ok("V17 authorised use 3 -> stock 7; use above stock rejected", near(st["LOCAL"], 7) and raises(F.trial().use, "LOCAL", 99.0, "EXPLICIT"))
ok("V18 same source key twice in a year rejected", raises((lambda: (lambda tt: (tt.accrue(2040, "CENTRAL", 1.0, "k"), tt.accrue(2040, "CENTRAL", 1.0, "k")))(S.SurplusFund().trial()))))
j = S.surplus_journal("LOCAL", 4.0); ok("V19 journal balanced and per scope", near(sum(a if d == "DR" else -a for _, d, a in j), 0) and j[0][0] == "LOCAL.deposit" and raises(S.surplus_journal, "X", 1.0))
ok("V20 debt identity: dDebt 10 = -(-12)... PB -12, interest 1, draw 0, acq 0, uncovered 2, surplus 1 -> -(-12)+1-0+0-2+1 = 12 -> residual -2", near(S.debt_identity_residual(10, -12, 1, 0, 0, 2, 1), -2))
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Results", "Test_Results.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["name", "result", "detail"])
    for n, c, d in res: w.writerow([n, "PASS" if c else "FAIL", d])
bad = [n for n, c, _ in res if not c]
print(f"{len(res)-len(bad)}/{len(res)} PASS"); [print("FAIL", n) for n in bad]
sys.exit(1 if bad else 0)
