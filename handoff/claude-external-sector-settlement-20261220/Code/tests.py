import sys, os, json, csv, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fin_sector as F, ext_sector as E
V = json.load(open(os.path.join(HERE, "..", "Data", "Hand_Vectors.json"))); R = []
def t(n, ok, d=""): R.append((n, "PASS" if ok else "FAIL", d)); print("PASS" if ok else "FAIL", n, d)
cl = lambda a, b, tol=1e-9: abs(a - b) <= tol
v = V["V1_arap"]; r = E.arap(v["open_unpaid"], v["accrued"], v["capacity"]); t("T1 unpaid carried when capacity is short (V1)", cl(r["paid"], v["paid"]) and cl(r["unpaid_close"], v["unpaid_close"]))
v = V["V2_arap_ample"]; r = E.arap(v["open_unpaid"], v["accrued"], v["capacity"]); t("T2 ample capacity clears opening unpaid first, no overpayment (V2)", cl(r["paid"], v["paid"]) and cl(r["unpaid_close"], v["unpaid_close"]))
v = V["V3_setoff"]; t("T3 set-off only within same counterparty+currency+contract (V3)", cl(E.authorized_setoff(v["export_claim"], v["import_claim"], True, True, True), v["authorized"]) and E.authorized_setoff(107, 80, True, False, True) == 0 and E.authorized_setoff(107, 80, True, True, False) == 0 and E.authorized_setoff(107, 80, False, True, True) == 0)
v = V["V4_capacity"]; t("T4 payment capacity = deposit + receipts - floor (V4)", cl(E.payment_capacity(v["open_deposit"], v["receipts"], v["floor"]), v["capacity"]) and E.payment_capacity(0, 0, 1) == 0)
v = V["V5_reinvest"]; b = F.new_book(); b = F.post(b, E.reinvested_earnings_entries(v["x"], "NFC"), allow_negative=True)
t("T5 reinvested earnings: non-cash, once, counter asset/liability (V5)", cl(F.get(b, "NFC", "DIRECT", "A"), v["dom_direct_asset_after"]) and cl(F.get(b, "ROW", "DIRECT", "L"), v["row_direct_liability_after"]) and F.get(b, "NFC", "DEP", "A") == 0)
try: E.reinvested_earnings_entries(1.0, "HH"); ok = False
except PermissionError: ok = True
t("T5b reinvested earnings are never household cash", ok)
fr = E.FlowRegister(); fr.register(("reinvest", 2030, "NFC"), "primary_income_noncash", 13.0)
try: fr.register(("reinvest", 2030, "NFC"), "transfer_cash", 13.0); ok = False
except RuntimeError: ok = True
t("T5c reinvested earnings cannot be booked twice", ok)
v = V["V6_iip"]; r = E.iip_reconcile(v["open"], v["transactions"], v["valuation"], v["other"], v["reported_close"]); t("T6 IIP roll and discrepancy kept (V6)", cl(r["close"], v["close"]) and cl(r["discrepancy"], v["discrepancy"]))
v = V["V7_bop"]; t("T7 errors and omissions = -(CA+KA+FA), not forced zero (V7)", cl(E.bop_identity(v["ca"], v["ka"], v["fa"])["eo"], v["eo"]))
v = V["V8_fx_valuation"]; e = E.fx_valuation_effect(v["usd_assets"], v["usd_liabilities"], v["yen_appreciation"]); t("T8 FX valuation is non-cash (V8)", cl(e["niip_change"], v["niip_change"]) and e["cash_change"] == 0)
v = V["V9_exchange"]; cb = E.CurrencyBook(); cb.set("H", "JPY", v["holder_jpy"]); cb.set("CP", "USD", v["cp_usd"])
t("T9 confirmed exchange conserves each currency (V9)", cb.exchange("H", "JPY", v["amount_jpy"], "CP", "USD", v["amount_usd"], True, True) and cl(cb.get("H", "JPY"), v["holder_jpy_after"]) and cl(cb.get("H", "USD"), v["holder_usd_after"]) and cl(cb.get("CP", "JPY"), v["cp_jpy_after"]) and cl(cb.get("CP", "USD"), v["cp_usd_after"]))
for nm, args in (("no contract", ("H", "JPY", 1, "CP", "USD", 1, False, True)), ("no path", ("H", "JPY", 1, "CP", "USD", 1, True, False)), ("no counterparty", ("H", "JPY", 1, "", "USD", 1, True, True)), ("currency unidentified", ("H", "JPY", 1, "CP", "UNIDENTIFIED", 1, True, True))):
    cb2 = E.CurrencyBook(); cb2.set("H", "JPY", 10); cb2.set("CP", "USD", 5)
    try: cb2.exchange(*args); ok = False
    except PermissionError: ok = True
    t(f"T9b exchange refused: {nm}", ok)
cb2 = E.CurrencyBook(); cb2.set("H", "JPY", 1); cb2.set("CP", "USD", 5)
try: cb2.exchange("H", "JPY", 4, "CP", "USD", 2, True, True); ok = False
except ValueError: ok = True
t("T9c exchange larger than the holder's own balance refused (no fictitious funds)", ok)
v = V["V10_priority"]; due = {k: x for k, x in v["due"]}
t("T10 settlement priority changes composition, not total (V10)", all(cl(E.settle_by_priority(v["cap"], due, ["trade", "income"])[k], v["trade_first"][k]) for k in due) and all(cl(E.settle_by_priority(v["cap"], due, ["income", "trade"])[k], v["income_first"][k]) for k in due) and all(cl(E.settle_by_priority(v["cap"], due, "proportional")[k], v["proportional"][k], 1e-8) for k in due))
try: E.authority_check(False); ok = False
except PermissionError: ok = True
t("T11 settlement without authority refused", ok and E.authority_check(True))
b = F.new_book()
for s, i, k, x in (("ROW", "DEP", "A", 1.0), ("NFC", "DEP", "A", 5.0), ("NFC", "EQ", "L", 5.0), ("ROW", "EQ", "L", 1.0)): F.set_(b, s, i, k, x)
try: F.post(b, E.counter_entries("ROW", "NFC", 3.0)); ok = False
except ValueError: ok = True
t("T12 ROW cannot pay more deposit than it holds (no automatic BOP financing)", ok)
b2 = F.post(b, E.counter_entries("ROW", "NFC", 1.0)); t("T12b payment within the ROW deposit works", cl(F.get(b2, "NFC", "DEP", "A"), 6.0) and cl(F.get(b2, "ROW", "DEP", "A"), 0.0))
b3 = F.post(F.new_book(), E.trade_credit_entries(4.0, "NFC", "ROW")); b3 = F.post(b3, E.counter_entries("ROW", "NFC", 0.0))
t("T13 trade credit creates a matching asset and liability", cl(F.get(b3, "NFC", "TRADE", "A"), 4.0) and cl(F.get(b3, "ROW", "TRADE", "L"), 4.0))
for it, ok0 in (("exports", "trade_export"), ("consumption_import_content", "trade_import_content"), ("property_income_from_abroad", "primary_income"), ("other_current_transfers_to_abroad", "secondary_income")):
    t(f"T14 classification {it}", E.classify(it, "ROW", "NFC")[0] == ok0)
try: E.classify("mystery", "ROW", "NFC"); ok = False
except ValueError: ok = True
t("T14b unclassified item refused", ok)
Q = E.Session(True); Q.trial(2030, {}); a = Q.commit(); Q.trial(2030, {})
try: Q.commit(); d = False
except RuntimeError: d = True
t("T15 trial/commit and duplicate commit rejection", a and d)
Q = E.Session(True); Q.trial(1, 1); Q.discard(); t("T15b discard", Q.committed == {})
Q = E.Session(False); Q.trial(1, 1); t("T15c OFF preserves state", Q.commit() is False and Q.committed == {})
random.seed(20261220); bad = 0
for k in range(500):
    bk = F.new_book()
    for s in ("ROW", "NFC", "FIN"): F.set_(bk, s, "DEP", "A", 10.0); F.set_(bk, s, "EQ", "L", 10.0)
    t0 = sum(x["A"] - x["L"] for s in bk.values() for x in s.values())
    for y in range(5):
        a, c = random.sample(["ROW", "NFC", "FIN"], 2); x = random.random() * 8
        try: bk = F.post(bk, E.counter_entries(a, c, x))
        except ValueError: pass
    if abs(sum(x["A"] - x["L"] for s in bk.values() for x in s.values()) - t0) > 1e-9 or min(F.get(bk, s, "DEP", "A") for s in bk) < -1e-12 or abs(sum(F.get(bk, s, "DEP", "A") for s in bk) - 30.0) > 1e-9: bad += 1
t("T16 500 random chains: deposits conserved, none negative", bad == 0, f"violations {bad}")
with open(os.path.join(HERE, "..", "Results", "Test_Results.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["test", "status", "detail"]); w.writerows(R)
print("TOTAL", len(R), "PASS", sum(r[1] == "PASS" for r in R), "FAIL", sum(r[1] == "FAIL" for r in R))
