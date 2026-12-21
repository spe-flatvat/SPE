"""Artificial hand-vector tests.  Expected values were derived BY HAND and written before gov_funds.py was first executed."""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gov_funds as G
res = []
def ok(n, c, d=""): res.append((n, bool(c), d))
def near(a, b, t=1e-9): return a is not None and abs(a - b) <= t
def raises(f, *a, **k):
    try: f(*a, **k)
    except (ValueError, RuntimeError, KeyError): return True
    return False
a = G.funding_position(-10, 6); b = G.funding_position(5, 0)
ok("V1 central deficit -10 with financing 6: uncovered 4, surplus 0; local balance 5: surplus 5 (coexist)", near(a["uncovered"], 4) and near(a["surplus"], 0) and near(b["surplus"], 5) and near(b["uncovered"], 0) and G.funding_position(None, 1) is None)
s = G.scope_year(10, 20, 25, financing_net=0)
ok("V2 cash: open 10 + receipts 20 - payments 25 = close 5, unpaid 0", near(s["close"], 5) and near(s["unpaid"], 0))
s = G.scope_year(2, 3, 10)
ok("V3 shortage: open 2 + 3 = 5 available, payments 10 -> paid 5, unpaid 5, close 0 (no plug)", near(s["paid"], 5) and near(s["unpaid"], 5) and near(s["close"], 0))
s = G.scope_year(10, 0, 4, acquisition=3, drawdown=1, financing_net=2)
ok("V4 acquisition/drawdown: avail 10+2+1 = 13, need 4+3 = 7 -> close 6", near(s["close"], 6) and near(s["paid"], 7))
ok("V5 unidentified input -> None; negative flow rejected", G.scope_year(None, 1, 1) is None and G.scope_year(1, None, 1) is None and raises(G.scope_year, 1, -1, 1))
j = G.deposit_posting("LOCAL", 4.0)
ok("V6 deposit +4: LOCAL.deposit DR 4, FIN.deposit_liability CR 4, balanced", ("LOCAL.deposit", "DR", 4.0) in j and ("FIN.deposit_liability", "CR", 4.0) in j)
j = G.deposit_posting("LOCAL", -3.0); ok("V7 deposit fall 3 reverses sides", ("LOCAL.deposit", "CR", 3.0) in j and ("FIN.deposit_liability", "DR", 3.0) in j)
ok("V8 double entry with the clearing ledger rejected; unknown scope rejected", raises(G.deposit_posting, "LOCAL", 1.0, "FIN", True) and raises(G.deposit_posting, "X", 1.0))
e = G.eliminate_internal([("CENTRAL", "LOCAL", 5.0, 5.0), ("LOCAL", "SOCIAL_SECURITY", 2.0, 2.0)])
ok("V9 internal transfers: central -5, local +3, SS +2, consolidated 0", near(e["by_scope"]["CENTRAL"], -5) and near(e["by_scope"]["LOCAL"], 3) and near(e["by_scope"]["SOCIAL_SECURITY"], 2) and near(e["consolidated"], 0))
ok("V10 one-sided, unequal or self transfer rejected", raises(G.eliminate_internal, [("CENTRAL", "LOCAL", 5.0, None)]) and raises(G.eliminate_internal, [("CENTRAL", "LOCAL", 5.0, 4.0)]) and raises(G.eliminate_internal, [("LOCAL", "LOCAL", 1.0, 1.0)]))
p = G.reclassify_total(100.0, {"CENTRAL": .4, "LOCAL": .5, "SOCIAL_SECURITY": .1})
ok("V11 reclassify 100 by shares .4/.5/.1: 40/50/10, total conserved", near(p["CENTRAL"], 40) and near(p["LOCAL"], 50) and near(p["SOCIAL_SECURITY"], 10) and near(sum(p.values()), 100))
ok("V12 unidentified share -> None; shares not summing to 1 rejected", G.reclassify_total(100.0, {"CENTRAL": .4, "LOCAL": None, "SOCIAL_SECURITY": .1}) is None and raises(G.reclassify_total, 100.0, {"CENTRAL": .5, "LOCAL": .5, "SOCIAL_SECURITY": .5}))
ok("V13 new asset needs a basis", G.reject_new_asset("observed stock") and raises(G.reject_new_asset, ""))
ok("V14 unmatched = memo - account: 100 - 40 = 60; None stays None", near(G.unmatched(100, 40), 60) and G.unmatched(None, 1) is None)
g = G.GovFunds({"LOCAL": 10.0}, enabled=True); t = g.trial(); t.post(2030, "LOCAL", "pb", 4.0, 4.0); r = t.commit(2030)
ok("V15 ON: LOCAL 10 + 4 = 14, memo 4", near(r["stock"]["LOCAL"], 14) and near(r["memo"]["LOCAL"], 4))
t = g.trial(); t.post(2031, "LOCAL", "pb", 6.0, 6.0); r = t.commit(2031)
ok("V16 carry-forward to next year: 14 + 6 = 20, memo 10", near(r["stock"]["LOCAL"], 20) and near(r["memo"]["LOCAL"], 10))
t = g.trial(); ok("V17 same year committed twice rejected", raises((lambda: (t.post(2031, "LOCAL", "x", 1.0), t.commit(2031)))))
t = g.trial(); t.post(2032, "LOCAL", "pb", 9.0, 9.0); t.discard(); ok("V18 discard leaves stock 20 and year 2032 open", near(g.stock["LOCAL"], 20) and 2032 not in g.years)
t = g.trial(); t.post(2032, "LOCAL", "pb", 1.0); ok("V19 duplicate source key rejected in a trial", raises(t.post, 2032, "LOCAL", "pb", 1.0))
t = g.trial(); t.post(2033, "CENTRAL", "d", -5.0)
ok("V20 stock would go negative -> rejected (no plug)", raises(t.commit, 2033))
o = G.GovFunds({"LOCAL": 10.0}); t = o.trial(); t.post(2030, "LOCAL", "pb", 4.0, 4.0); r = t.commit(2030)
ok("V21 OFF regression: commit records nothing (stock 10, memo 0)", near(r["stock"]["LOCAL"], 10) and near(r["memo"]["LOCAL"], 0))
ok("V22 central deficit and local surplus coexist without transfer: central stock unchanged, local up", near(g.stock["CENTRAL"], 0.0) and near(g.stock["LOCAL"], 20))
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Results", "Test_Results.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["name", "result", "detail"])
    for n, c, d in res: w.writerow([n, "PASS" if c else "FAIL", d])
bad = [n for n, c, _ in res if not c]
print(f"{len(res)-len(bad)}/{len(res)} PASS"); [print("FAIL", n) for n in bad]
sys.exit(1 if bad else 0)
