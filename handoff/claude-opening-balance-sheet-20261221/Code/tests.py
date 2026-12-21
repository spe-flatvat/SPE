"""Artificial hand-vector tests (toy balance sheet; not data).  Expected values were fixed by hand BEFORE opening_bs.py was first executed.
Toy (trn): HH DEP asset 100, LOAN liab 30; NFC DEP asset 50, LOAN liab 50; FIN DEP liab 150, LOAN asset 80, BOND asset 40; GOV BOND liab 40."""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import opening_bs as O
res = []
def ok(n, c, d=""): res.append((n, bool(c), d))
def near(a, b, t=1e-9): return a is not None and abs(a - b) <= t
def raises(f, *a, **k):
    try: f(*a, **k)
    except (ValueError, RuntimeError, KeyError): return True
    return False
def toy():
    return {("HH", "DEP"): (100.0, 0.0), ("HH", "LOAN"): (0.0, 30.0), ("NFC", "DEP"): (50.0, 0.0), ("NFC", "LOAN"): (0.0, 50.0),
            ("FIN", "DEP"): (0.0, 150.0), ("FIN", "LOAN"): (80.0, 0.0), ("FIN", "BOND"): (40.0, 0.0), ("GOV", "BOND"): (0.0, 40.0)}
EV = dict(key="E1", period="2026-03-31", boundary="HH_NFC_FIN", source="toy")
b = toy()
ok("T1 counterpart gap DEP/LOAN/BOND all 0", all(near(O.counterpart_gap(b, i), 0) for i in ("DEP", "LOAN", "BOND")))
n = O.sector_net(b)
ok("T2 sector net HH 70, NFC 0, FIN -30, GOV -40, sum 0", near(n["HH"], 70) and near(n["NFC"], 0) and near(n["FIN"], -30) and near(n["GOV"], -40) and near(sum(n.values()), 0))
r = O.reclassify(b, "DEP", "HH", "NFC", 20.0)
ok("T3 reclassify 20 HH->NFC: HH 80, NFC 70, total 150, FIN liability 150, net sum 0", near(r[("HH", "DEP")][0], 80) and near(r[("NFC", "DEP")][0], 70) and near(O.counterpart_gap(r, "DEP"), 0) and near(sum(O.sector_net(r).values()), 0) and near(b[("HH", "DEP")][0], 100))
ok("T4 reclassify more than holder balance rejected; self move rejected; negative rejected", raises(O.reclassify, b, "DEP", "HH", "NFC", 120.0) and raises(O.reclassify, b, "DEP", "HH", "HH", 1.0) and raises(O.reclassify, b, "DEP", "HH", "NFC", -1.0))
ok("T5 one-sided replacement (HH DEP to 120 only) rejected", raises(O.replace_pair, b, [("HH", "DEP", "asset", 120.0)], "DEP", EV))
r = O.replace_pair(b, [("HH", "DEP", "asset", 120.0), ("FIN", "DEP", "liability", 170.0)], "DEP", EV)
ok("T6 paired replacement: gap 0, HH net +20 -> 90, FIN net -20 -> -50, sum 0", near(O.counterpart_gap(r, "DEP"), 0) and near(O.sector_net(r)["HH"], 90) and near(O.sector_net(r)["FIN"], -50) and near(sum(O.sector_net(r).values()), 0))
bad = dict(EV, source="")
ok("T7 evidence missing, unknown counterparty, period mismatch, boundary mismatch rejected",
   raises(O.replace_pair, b, [("HH", "DEP", "asset", 120.0), ("FIN", "DEP", "liability", 170.0)], "DEP", bad) and
   raises(O.replace_pair, b, [("HH", "DEP", "asset", 120.0), ("UNKNOWN", "DEP", "liability", 170.0)], "DEP", EV) and
   raises(O.replace_pair, b, [("HH", "DEP", "asset", 120.0), ("FIN", "DEP", "liability", 170.0)], "DEP", EV, target_period="2024-12-31") and
   raises(O.replace_pair, b, [("HH", "DEP", "asset", 120.0), ("FIN", "DEP", "liability", 170.0)], "DEP", EV, model_boundary="HH_ONLY"))
c = toy(); c[("HH", "OTHER")] = (None, 0.0)
ok("T8 unidentified OTHER (None) -> gap None and HH net None; other sectors unaffected", O.counterpart_gap(c, "OTHER") is None and O.sector_net(c)["HH"] is None and near(O.sector_net(c)["NFC"], 0))
st = O.OpeningBS(toy(), enabled=True); t = st.trial(); t.replace_pair([("HH", "DEP", "asset", 120.0), ("FIN", "DEP", "liability", 170.0)], "DEP", EV); out = t.commit()
ok("T9 commit applies the pair once; duplicate evidence key in a later trial rejected", near(out[("HH", "DEP")][0], 120) and raises(lambda: st.trial().replace_pair([("HH", "DEP", "asset", 130.0), ("FIN", "DEP", "liability", 180.0)], "DEP", EV)))
ok("T10 initialisation is once only: second commit rejected", raises(lambda: st.trial().commit()))
off = O.OpeningBS(toy()); t = off.trial(); t.replace_pair([("HH", "DEP", "asset", 120.0), ("FIN", "DEP", "liability", 170.0)], "DEP", EV); o = t.commit()
ok("T11 OFF (default): committed state equals the original opening, HH DEP 100", near(o[("HH", "DEP")][0], 100) and near(o[("FIN", "DEP")][1], 150))
d = O.OpeningBS(toy(), enabled=True); t = d.trial(); t.replace_pair([("HH", "DEP", "asset", 120.0), ("FIN", "DEP", "liability", 170.0)], "DEP", EV); t.discard()
ok("T12 discard leaves state, and the key can be reused afterwards", near(d.state[("HH", "DEP")][0], 100) and not d.keys)
ok("T13 unrecorded stock without a counter-liability rejected", raises(O.add_unrecorded, b, "GG", "DEP", 10.0, None, EV))
r = O.add_unrecorded(b, "GG", "DEP", 10.0, "FIN", EV)
ok("T14 unrecorded stock with FIN liability: gap 0, GG net +10, FIN net -10 (-40), no free-use flag", near(O.counterpart_gap(r, "DEP"), 0) and near(O.sector_net(r)["GG"], 10) and near(O.sector_net(r)["FIN"], -40) and r[("GG", "DEP")][2] is False)
ok("T15 fixed-rate arithmetic: 1000 x 0.5% = 5", near(O.fixed_rate_interest(1000.0, 0.005), 5.0) and O.fixed_rate_interest(None, 0.005) is None)
e = toy(); e[("FIN", "RESV")] = (20.0, 0.0)
ok("T16 FIN own reserve does not offset customer deposit liability: DEP gap 0 and RESV gap +20", near(O.counterpart_gap(e, "DEP"), 0) and near(O.counterpart_gap(e, "RESV"), 20))
d = O.difference(100.0, 90.0); ok("T17 difference: observed - model = +10; None stays None", near(d, 10) and O.difference(None, 1.0) is None and O.difference(1.0, None) is None)
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Results", "Test_Results.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["name", "result", "detail"])
    for n_, c_, d_ in res: w.writerow([n_, "PASS" if c_ else "FAIL", d_])
bad_ = [n_ for n_, c_, _ in res if not c_]
print(f"{len(res)-len(bad_)}/{len(res)} PASS"); [print("FAIL", n_) for n_ in bad_]
sys.exit(1 if bad_ else 0)
