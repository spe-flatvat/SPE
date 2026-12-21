"""Artificial hand-vector tests (toy numbers, not data).  Expected values were fixed by hand BEFORE gov_transfer.py was first executed.
Toy T1: GOV -> UNID, accrued 100, cash 90 (10 unpaid), nature UNCLASSIFIED_OUTLAY."""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gov_transfer as G
res = []
def ok(n, c, d=""): res.append((n, bool(c), d))
def near(a, b, t=1e-9): return a is not None and abs(a - b) <= t
def raises(f, *a, **k):
    try: f(*a, **k)
    except (ValueError, RuntimeError, KeyError): return True
    return False
T1 = dict(id="T1", payer="GOV", payee="UNID", nature="UNCLASSIFIED_OUTLAY", accrued=100.0, cash=90.0, key=None)
def P(nature, payee, acc, cash, key, payer=None):
    d = dict(nature=nature, payee=payee, accrued=acc, cash=cash, key=key)
    if payer: d["payer"] = payer
    return d
parts = [P("WAGE", "HH", 30.0, 27.0, "E1"), P("INTERMEDIATE", "NFC", 20.0, 18.0, "E2"), P("UNCLASSIFIED_OUTLAY", "UNID", 50.0, 45.0, None)]
r = G.split_txn(T1, parts)
ef = G.deposit_effects(r)
ok("V1 split 30/20/50: accrued 100, cash 90 conserved; deposits GOV -90, HH +27, NFC +18, UNID +45, sum 0", near(sum(p["accrued"] for p in r), 100) and near(ef["GOV"], -90) and near(ef["HH"], 27) and near(ef["NFC"], 18) and near(ef["UNID"], 45) and near(sum(ef.values()), 0))
ok("V2 parts summing to 99 rejected", raises(G.split_txn, T1, [P("WAGE", "HH", 30.0, 27.0, "E1"), P("UNCLASSIFIED_OUTLAY", "UNID", 69.0, 63.0, None)]))
ok("V3 identified part without evidence key rejected", raises(G.split_txn, T1, [P("WAGE", "HH", 30.0, 27.0, None), P("UNCLASSIFIED_OUTLAY", "UNID", 70.0, 63.0, None)]))
ok("V4 unknown payee rejected", raises(G.split_txn, T1, [P("WAGE", "UNKNOWN", 30.0, 27.0, "E1"), P("UNCLASSIFIED_OUTLAY", "UNID", 70.0, 63.0, None)]))
ok("V5 cash above accrued rejected", raises(G.split_txn, T1, [P("WAGE", "HH", 30.0, 31.0, "E1"), P("UNCLASSIFIED_OUTLAY", "UNID", 70.0, 59.0, None)]))
ok("V6 non-cash nature (CFC) with cash > 0 rejected", raises(G.split_txn, T1, [P("CFC", "UNID", 20.0, 5.0, "E3"), P("UNCLASSIFIED_OUTLAY", "UNID", 80.0, 85.0, None)]))
ok("V7 CFC 20 with cash 0 and rest cash 80 without declared removal: cash total 80 != 90 rejected", raises(G.split_txn, T1, [P("CFC", "UNID", 20.0, 0.0, "E3"), P("UNCLASSIFIED_OUTLAY", "UNID", 80.0, 80.0, None)]))
r = G.split_txn(T1, [P("CFC", "UNID", 20.0, 0.0, "E3"), P("UNCLASSIFIED_OUTLAY", "UNID", 80.0, 80.0, None)], removed_cash=10.0)
ef = G.deposit_effects(r)
ok("V8 declared two-sided removal of 10: GOV -80, UNID +80 (payer and payee both reduced by 10)", near(ef["GOV"], -80) and near(ef["UNID"], 80) and near(sum(ef.values()), 0))
ok("V8b removal larger than the cash of non-cash parts' accrual rejected; negative removal rejected", raises(G.split_txn, T1, [P("CFC", "UNID", 20.0, 0.0, "E3"), P("UNCLASSIFIED_OUTLAY", "UNID", 80.0, 80.0, None)], removed_cash=25.0) and raises(G.split_txn, T1, parts, removed_cash=-1.0))
e = G.consolidate([dict(payer="GOV", payee="SS", accrued=40.0, cash=40.0, side_payer=True, side_payee=True), dict(payer="SS", payee="UNID", accrued=17.83, cash=15.0, side_payer=True, side_payee=True)], gg=("GOV", "SS", "LOCAL"))
ok("V9 internal GOV->SS 40 eliminated; external SS->UNID 17.83 (cash 15) remains", len(e) == 1 and near(e[0]["accrued"], 17.83) and near(e[0]["cash"], 15.0))
ok("V10 one-sided internal transfer rejected", raises(G.consolidate, [dict(payer="GOV", payee="SS", accrued=40.0, cash=40.0, side_payer=True, side_payee=False)], gg=("GOV", "SS")))
R = dict(id="R1", payer="UNID", payee="GOV", nature="OTHER_REVENUE", accrued=13.93, cash=13.93, key=None)
rr = G.split_txn(R, [P("SALES", "GOV", 6.0, 6.0, "N1", payer="UNID"), P("DIVIDEND", "GOV", 3.0, 3.0, "N2", payer="UNID"), P("OTHER_TRANSFER", "GOV", 4.0, 4.0, "N3", payer="UNID"), P("OTHER_REVENUE", "GOV", 0.93, 0.93, None, payer="UNID")])
ef = G.deposit_effects(rr)
ok("V11 non-tax revenue split by nature, payer stays UNID: UNID -13.93, GOV +13.93, accrued conserved", near(ef["UNID"], -13.93) and near(ef["GOV"], 13.93) and near(sum(p["accrued"] for p in rr), 13.93))
ok("V12 payee None maps to UNID in deposit effects", near(G.deposit_effects([dict(payer="GOV", payee=None, accrued=10.0, cash=10.0)])["UNID"], 10.0))
ok("V13 unpaid: accrued 100, cash 90 -> unpaid 10 on the whole, and per part 3/2/5", near(G.unpaid(r_ := G.split_txn(T1, parts)), 10.0) and [round(x, 9) for x in G.unpaid_by_part(r_)] == [3.0, 2.0, 5.0])
L = G.TransferLedger(enabled=True); t = L.trial(); t.add_split(2026, T1, parts); out = t.commit(2026)
ok("V14 commit applies the split once; year 2026 recorded", len(out[2026]) == 3 and 2026 in L.years)
ok("V15 same year committed twice rejected; same evidence key in a later year rejected", raises(lambda: L.trial().commit(2026)) and raises(lambda: L.trial().add_split(2027, T1, parts)))
d = G.TransferLedger(enabled=True); t = d.trial(); t.add_split(2026, T1, parts); t.discard()
ok("V16 discard leaves ledger empty and evidence keys reusable", not d.years and not d.keys and G.TransferLedger(enabled=True).trial().add_split(2026, T1, parts) is None)
off = G.TransferLedger(); t = off.trial(); t.add_split(2026, T1, parts); o = t.commit(2026)
ok("V17 OFF (default): committed year keeps the original single transaction (accrued 100, payee UNID)", len(o[2026]) == 1 and near(o[2026][0]["accrued"], 100) and o[2026][0]["payee"] == "UNID")
ok("V18 already-booked identified item (existing key) rejected as double count", raises(G.split_txn, T1, parts, existing_keys={"E2"}))
ok("V19 imputed contribution (non-cash nature) can never carry cash", raises(G.split_txn, dict(T1, nature="UNCLASSIFIED_OUTLAY"), [P("IMPUTED_CONTRIBUTION", "SS", 5.0, 1.0, "E9"), P("UNCLASSIFIED_OUTLAY", "UNID", 95.0, 89.0, None)]))
ok("V20 nonmarket in-kind share: 64 in total with SS-specific share 0.25 -> non-market 16, market 48; None share stays None", G.inkind_split(64.0, 0.25) == (16.0, 48.0) and G.inkind_split(64.0, None) is None)
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Results", "Test_Results.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["name", "result", "detail"])
    for n_, c_, d_ in res: w.writerow([n_, "PASS" if c_ else "FAIL", d_])
bad = [n_ for n_, c_, _ in res if not c_]
print(f"{len(res)-len(bad)}/{len(res)} PASS"); [print("FAIL", n_) for n_ in bad]
sys.exit(1 if bad else 0)
