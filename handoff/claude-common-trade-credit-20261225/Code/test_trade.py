"""Hand-calculated expectations for NativeTrade.settle (existing code, unmodified). Usage: test_trade.py STAGE_DIR
Expectations were written before execution (Logs/Checker_initial_notes.log); tolerance 1e-8."""
import sys, csv
sys.path.insert(0, sys.argv[1])
import NativeTrade as T
TOL = 1e-8
rows = []
def case(cid, desc, got, exp):
    ok = all(abs(g - e) <= TOL for g, e in zip(got, exp))
    rows.append([cid, desc, "PASS" if ok else "FAIL", str([round(g, 8) for g in got]), str(list(exp))])
def run(lines, rep=(), opening=None, prev=None, days=30, supply=None):
    return T.settle(lines, list(rep), opening or {}, prev or {}, days, supply)
def inv(ev, i=0): return ev[i]
# T1 normal: fully paid, no credit
rem, orders, wh, ev, roll = run([(2030, "HH", "NFC", "consumption_incl_vat", 100., 100.)], prev={("HH", "NFC", "consumption_incl_vat"): 365.})
case("T1", "normal fully paid: credit 0, undelivered 0", (ev[0]["credit"], ev[0]["undelivered"]), (0., 0.))
# T2 partial: unpaid 40, limit = 365*30/365 = 30 -> credit 30, undelivered 10
rem, orders, wh, ev, roll = run([(2030, "FIN", "NFC", "consumption_incl_vat", 100., 60.)], prev={("FIN", "NFC", "consumption_incl_vat"): 365.})
case("T2", "partial payment, credit limit 30: credit 30, undelivered 10", (ev[0]["credit"], ev[0]["undelivered"]), (30., 10.))
# T3 ROW buyer: no identified terms -> credit 0, whole unpaid is unidentified deferral (legacy gross claim)
rem, orders, wh, ev, roll = run([(2030, "ROW", "NFC", "exports", 100., 20.)], prev={("ROW", "NFC", "exports"): 365.})
case("T3", "ROW buyer: credit 0, unidentified deferral 80, terms UNIDENTIFIED", (ev[0]["credit"], ev[0]["unidentified_deferral"], float(ev[0]["terms"] == "UNIDENTIFIED")), (0., 80., 1.))
# T4 old claim, partial next-year recovery: opening 50, paid 20 -> remaining 30
key = (2029, "FIN", "NFC", "consumption_incl_vat")
rem, orders, wh, ev, roll = run([(2030, "FIN", "NFC", "consumption_incl_vat", 10., 10.)], rep=[(2030, "FIN", "NFC", "consumption_incl_vat", 2029, 20.)], opening={key: 50.}, prev={("FIN", "NFC", "consumption_incl_vat"): 365.})
case("T4", "old claim 50, recovery 20 -> remaining 30 (roll identity open+new-paid=close)", (rem[key], [r for r in roll if r["origin_year"] == 2029][0]["receivable_close"]), (30., 30.))
# T5 supply exhaustion: domestic supply 100, cash 90 -> room 10; unpaid 40, limit 30 -> credit limited by room 10
rem, orders, wh, ev, roll = run([(2030, "FIN", "NFC", "consumption_incl_vat", 130., 90.)], prev={("FIN", "NFC", "consumption_incl_vat"): 365.}, supply=100.)
case("T5", "supply exhaustion: room 10 -> credit 10, supply_short 20 (30-10)", (ev[0]["credit"], ev[0]["supply_short"]), (10., 20.))
# T6 double use: two invoices same key, unpaid 20 each, limit 30 -> 20 then 10
rem, orders, wh, ev, roll = run([(2030, "FIN", "NFC", "consumption_incl_vat", 50., 30.), (2030, "FIN", "NFC", "consumption_incl_vat", 50., 30.)], prev={("FIN", "NFC", "consumption_incl_vat"): 365.})
case("T6", "no double use of the credit limit: credits 20 then 10", (ev[0]["credit"], ev[1]["credit"]), (20., 10.))
# T7 days=0 : no credit
rem, orders, wh, ev, roll = run([(2030, "FIN", "NFC", "consumption_incl_vat", 100., 60.)], prev={("FIN", "NFC", "consumption_incl_vat"): 365.}, days=0)
case("T7", "days 0: credit 0, undelivered 40", (ev[0]["credit"], ev[0]["undelivered"]), (0., 40.))
w = csv.writer(open(sys.argv[2], "w", newline="", encoding="utf-8"), lineterminator="\n"); w.writerow(["id", "description", "status", "got", "expected"]); w.writerows(rows)
print({s: sum(1 for r in rows if r[2] == s) for s in ("PASS", "FAIL")})
for r in rows: print(r[0], r[2], r[3], r[4])
