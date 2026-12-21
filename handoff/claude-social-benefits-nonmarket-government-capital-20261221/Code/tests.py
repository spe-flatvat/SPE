"""Artificial tests; hand vectors fixed BEFORE the first run (see Logs/tests_first_run.log).  usage: tests.py <out_csv>"""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gov_social as G
R = []
def t(name, expected, got, tol=1e-12):
    ok = (abs(expected - got) <= tol) if isinstance(expected, (int, float)) and isinstance(got, (int, float)) else expected == got
    R.append([name, expected, got, "PASS" if ok else "FAIL"])
def raises(name, f):
    try: f(); R.append([name, "FormationError", "no error", "FAIL"])
    except G.FormationError as e: R.append([name, "FormationError", "FormationError", "PASS"])
# T1 producer-aggregate split
s = G.producer_aggregate_split(10, 8, 0.2)
t("T01 NFC accrued", 8.0, s["NFC"][0]); t("T01 NFC cash", 6.4, s["NFC"][1]); t("T01 ROW accrued", 2.0, s["ROW"][0]); t("T01 ROW cash", 1.6, s["ROW"][1])
# T2 unidentified / invalid
t("T02 share None -> None (stays UNID)", None, G.producer_aggregate_split(10, 8, None))
raises("T02 share 1.2", lambda: G.producer_aggregate_split(10, 8, 1.2)); raises("T02 negative amount", lambda: G.producer_aggregate_split(-1, 0, 0.2))
raises("T02 cash > accrued", lambda: G.producer_aggregate_split(10, 11, 0.2)); raises("T02 NaN", lambda: G.producer_aggregate_split(float("nan"), 0, 0.2))
# T3 non-cash removal
o, rem = G.remove_noncash(dict(payer="GOV", payee="UNID", nature="NONCASH_IMPUTED", accrued=0.5, cash=0.5, key="k"))
t("T03 cash after", 0.0, o["cash"]); t("T03 removed", 0.5, rem); t("T03 accrued kept", 0.5, o["accrued"])
# T4 split with removed cash and deposit effects
orig = dict(payer="GOV", payee="UNID", nature="UNCLASSIFIED", accrued=60.0, cash=50.0, key="o1")
parts = [dict(party="NFC", nature="CASH_PAYMENT", accrued=30.0, cash=30.0, key="p1"), dict(party="ROW", nature="CASH_PAYMENT", accrued=10.0, cash=10.0, key="p2")]
pieces = G.split_txn(orig, parts, (), 5.0)
res = pieces[-1]
t("T04 residual accrued", 20.0, res["accrued"]); t("T04 residual cash", 5.0, res["cash"]); t("T04 residual nature", "UNIDENTIFIED", res["nature"])
t("T04 accrued conserved", 60.0, sum(p["accrued"] for p in pieces))
e = G.deposit_effects(orig, pieces, 5.0)
t("T04 dep NFC", 30.0, e["NFC"]); t("T04 dep ROW", 10.0, e["ROW"]); t("T04 dep UNID", -45.0, e["UNID"]); t("T04 dep GOV", 5.0, e["GOV"]); t("T04 sum of deposits", 0.0, sum(e.values()))
e0 = G.deposit_effects(orig, G.split_txn(orig, parts, (), 0.0), 0.0); t("T04b no removal: sum 0", 0.0, sum(e0.values())); t("T04b UNID", -40.0, e0["UNID"])
# UNID as payer (non-tax type): payer UNID pays 14 to GOV; identified payer NFC pays 6 -> UNID deposit +6 relative to booked, NFC -6
o2 = dict(payer="UNID", payee="GOV", nature="OTHER", accrued=14.0, cash=14.0, key="o2")
pc = G.split_txn(o2, [dict(party="NFC", nature="CASH_PAYMENT", accrued=6.0, cash=6.0, key="q1")]); e2 = G.deposit_effects(o2, pc)
t("T04c payer-side NFC", -6.0, e2["NFC"]); t("T04c payer-side UNID", 6.0, e2["UNID"])
# T5 demand remainder
t("T05 remainder after", 210.0, G.demand_remainder_after(240.0, 30.0)); raises("T05 connected > remainder", lambda: G.demand_remainder_after(240.0, 250.0))
# T6 conservation
raises("T06 accrued exceeds", lambda: G.split_txn(orig, [dict(party="NFC", nature="CASH_PAYMENT", accrued=61.0, cash=40.0, key="a")]))
raises("T06 cash exceeds incl. removal", lambda: G.split_txn(orig, [dict(party="NFC", nature="CASH_PAYMENT", accrued=40.0, cash=48.0, key="a")], (), 5.0))
# T7 evidence keys
raises("T07 duplicate key in parts", lambda: G.split_txn(orig, [dict(party="NFC", nature="CASH_PAYMENT", accrued=1.0, cash=1.0, key="x"), dict(party="ROW", nature="CASH_PAYMENT", accrued=1.0, cash=1.0, key="x")]))
raises("T07 existing key", lambda: G.split_txn(orig, [dict(party="NFC", nature="CASH_PAYMENT", accrued=1.0, cash=1.0, key="x")], ("x",)))
raises("T07 empty key", lambda: G.split_txn(orig, [dict(party="NFC", nature="CASH_PAYMENT", accrued=1.0, cash=1.0, key="")]))
# T8 nature rules
raises("T08 noncash with cash", lambda: G.split_txn(orig, [dict(party="HH", nature="NONCASH_IMPUTED", accrued=1.0, cash=0.1, key="n")]))
raises("T08 part cash > accrued", lambda: G.split_txn(orig, [dict(party="NFC", nature="CASH_PAYMENT", accrued=1.0, cash=2.0, key="n")]))
raises("T08 party UNID", lambda: G.split_txn(orig, [dict(party="UNID", nature="CASH_PAYMENT", accrued=1.0, cash=1.0, key="n")]))
raises("T08 no UNID side", lambda: G.split_txn(dict(payer="GOV", payee="NFC", nature="x", accrued=1.0, cash=1.0, key="z"), []))
# T9 ledger
L = G.FormationLedger(enabled=False); L.trial(2026); L.add_split(orig, parts, 5.0); out = L.commit(); t("T09 OFF commit returns nothing", [], out); t("T09 OFF nothing committed", {}, L.committed)
L = G.FormationLedger(enabled=True); L.trial(2026); L.add_split(orig, parts, 5.0); L.commit(); t("T09 ON committed years", [2026], list(L.committed))
raises("T09 year twice", lambda: L.trial(2026))
L.trial(2027); raises("T09 key reuse across years", lambda: L.add_split(orig, parts, 5.0)); L.discard(); t("T09 discard leaves no 2027", False, 2027 in L.committed)
L.trial(2027); L.add_split(orig, [dict(party="NFC", nature="CASH_PAYMENT", accrued=1.0, cash=1.0, key="new1")]); L.discard(); L.trial(2027); L.add_split(orig, [dict(party="NFC", nature="CASH_PAYMENT", accrued=1.0, cash=1.0, key="new1")]); L.commit(); t("T09 discarded key reusable", True, 2027 in L.committed)
# T10 carry forward
c = G.carry_forward({("GOV", "UNID"): 1.0}, [dict(payer="GOV", payee="UNID", accrued=10.0, cash=8.0), dict(payer="SS", payee="HH", accrued=5.0, cash=5.0)])
t("T10 payable GOV-UNID", 3.0, c[("GOV", "UNID")]); t("T10 no payable SS-HH", False, ("SS", "HH") in c); t("T10 unpaid", 2.0, G.unpaid(dict(accrued=10.0, cash=8.0)))
# T11 GOV cash link
g = G.gov_cash_effect(0.234); t("T11 GOV cash", 0.234, g["GOV_cash_delta"]); t("T11 financing need", -0.234, g["GOV_financing_need_delta"])
# T12 gap decomposition
d = G.gap_decomposition([100, 110, 115], [100, 112, 122], [0, -5, -6], [0, -4, -6], [0, 3, 1], [0, 1, 2])
t("T12 gap t1", -2.0, d[0]["gap"]); t("T12 gap t2", -7.0, d[1]["gap"]); t("T12 d_need t2", -6.0, d[1]["d_need"]); t("T12 d_unc t2", -1.0, d[1]["d_unc"]); t("T12 d_pb t1", -1.0, d[0]["d_pb"])
with open(sys.argv[1], "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["test", "expected", "got", "result"]); w.writerows(R)
n = sum(r[3] == "PASS" for r in R); print(f"{n}/{len(R)} PASS"); sys.exit(0 if n == len(R) else 1)
