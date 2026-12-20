"""Artificial tests and independent hand vectors for ext_settle.  Writes Results/Test_Results.csv and Logs/tests.log."""
import json, csv, random, sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import ext_settle as X
HV = json.load(open(os.path.join(ROOT, "Data", "Hand_Vectors.json")))
rows = []
def chk(name, ok, detail=""):
    rows.append((name, "PASS" if ok else "FAIL", detail)); print(("PASS " if ok else "FAIL ") + name, detail)
near = lambda a, b, t=1e-9: abs(a - b) <= t
v = HV["V1_yen_short"]; r = X.settle_deposit(v["due"], v["payer_dep"])
chk("V1 yen deposit shortage", near(r["paid"], v["paid"]) and near(r["unpaid"], v["unpaid"]), f"paid={r['paid']} unpaid={r['unpaid']}")
acc = {("ROW", "A:DEP_JPY"): 4.0, ("NFC", "A:CLAIM_ROW"): 10.0, ("ROW", "L:CLAIM_ROW"): 10.0}
res = X.settle_year(acc, [dict(id="c", payee="NFC", due_jpy=10.0)], ("YEN_DEPOSIT",))
chk("V1b yen deposit bookings", near(res["accounts"][("ROW", "A:DEP_JPY")], v["row_dep_after"]) and near(res["accounts"][("NFC", "A:DEP_JPY")], v["nfc_dep_gain"]) and near(res["accounts"][("NFC", "A:CLAIM_ROW")], 6.0), "")
v = HV["V2_yen_ample"]; r = X.settle_deposit(v["due"], v["payer_dep"])
chk("V2 yen deposit ample", near(r["paid"], v["paid"]) and near(25 - r["paid"], v["row_dep_after"]), "")
v = HV["V3_fx"]; r = X.settle_fx(v["due_jpy"], v["rate"], v["payer_units"]); rv = X.revalue(v["units_paid"], v["rate"], v["reval_rate1"])
chk("V3 FX asset settlement units and JPY", near(r["paid"], v["paid_jpy"]) and near(r["unpaid"], v["unpaid"]) and near(r["units"], v["units_paid"]), f"paid={r['paid']}")
chk("V3b valuation separated from cash/income/GDP", near(rv["valuation_jpy"], v["valuation_jpy"]) and rv["cash"] == 0 and rv["income"] == 0 and rv["gdp"] == 0, f"val={rv['valuation_jpy']}")
v = HV["V4_bank"]; fin = dict(equity=v["equity"], reserves=v["reserves"], deposits=v["deposits"], assets=v["assets"]); r = X.settle_bank_purchase(v["due"], fin, {})
chk("V4 bank purchase caps (capital, liquidity) and binding", near(r["cap_capital"], v["cap_capital"], 1e-6) and near(r["cap_liquidity"], v["cap_liquidity"]) and near(r["paid"], v["paid"]) and r["binding"] == "liquidity", f"paid={r['paid']} binding={r['binding']}")
chk("V4b liquidity floor held after leak", fin["reserves"] - r["leak_memo"] >= 0.15 * (fin["deposits"] + r["paid"]) - 1e-9 and near(fin["reserves"] - r["leak_memo"], v["reserves_after_leak"]), f"{fin['reserves']-r['leak_memo']}")
chk("V4c customer deposit vs own settlement asset separated", any(e["inst"] == "L:DEP" for e in r["entries"]) and not any(e["inst"] == "A:RESERVE" for e in r["entries"]), "L:DEP booked, reserve only in memo")
v = HV["V5_investor"]
chk("V5 investor cap", near(X.settle_investor_funded(v["due"], v["dep"], v["cap"])["paid"], v["paid_cap"]), "")
chk("V5b investor floor", near(X.settle_investor_funded(v["due"], v["dep"], floor=v["floor"])["paid"], v["paid_floor"]), "")
v = HV["V6_offset"]; o = X.offset(v["a"], v["b"], True, True, True)
chk("V6 offset same party/currency/agreement", near(o["amount"], v["amount"]) and near(o["a_after"], v["a_after"]) and near(o["b_after"], v["b_after"]) and o["cash"] == 0, "")
chk("V6b offset refused without agreement or other currency", X.offset(107, 25, True, True, False)["amount"] == 0 and X.offset(107, 25, True, False, True)["amount"] == 0 and X.offset(107, 25, False, True, True)["amount"] == 0, "")
v = HV["V7_old_recovery"]; o = X.recover_old({2027: 5, 2028: 7}, v["funds"])
chk("V7 old claim recovery FIFO", near(o["recovered"][2027], v["rec2027"]) and near(o["recovered"][2028], v["rec2028"]) and near(o["remaining_claims"][2028], v["remaining2028"]) and near(o["funds_left"], v["funds_left"]), "")
chk("V7b no old recovery without leftover funds", X.recover_old({2027: 5}, 0.0)["total"] == v["funds_zero_total"], "")
v = HV["V8_trade_credit"]; t = X.classify_trade_credit(v["unpaid"], v["envelope"])
chk("V8 trade credit envelope vs arrears", near(t["trade_credit"], v["trade_credit"]) and near(t["arrears"], v["arrears"], 1e-9) and t["cash"] == 0, "")
v = HV["V9_reinvest"]; rn = X.reinvest_noncash(v["x"])
chk("V9 reinvested earnings non-cash", rn["cash"] == 0 and rn["claim_change"] == 0 and near(sum(e["delta"] for e in rn["entries"] if e["inst"].startswith("A:")), v["equity_resident"]) and near(sum(e["delta"] for e in rn["entries"] if e["inst"].startswith("L:")), v["equity_row"]), "")
v = HV["V10_bop"]; b = X.bop_reconcile(v["ca"], v["ka"], v["fa"])
chk("V10 BOP residual reported and not filled", near(b["residual"], v["residual"]) and b["filled"] is False, "")
v = HV["V12_chain"]
acc = {("ROW", "A:DEP_JPY"): 4.0, ("HH", "A:DEP_JPY"): 100.0, ("NFC", "A:CLAIM_ROW"): 10.0, ("ROW", "L:CLAIM_ROW"): 10.0}
res = X.settle_year(acc, [dict(id="c", payee="NFC", due_jpy=10.0)], ("YEN_DEPOSIT", "INVESTOR_FUNDED"))
a = res["accounts"]
chk("V12 chain yen then investor: no double counting", near(res["unpaid_total"], v["unpaid"]) and near(a[("NFC", "A:CLAIM_ROW")] , 0.0) and near(a[("NFC", "A:DEP_JPY")], v["nfc_dep"]) and near(a[("HH", "A:DEP_JPY")], v["hh_dep_after"]) and near(a[("ROW", "A:DEP_JPY")], v["row_dep_after"]), f"unpaid={res['unpaid_total']}")
chk("V12b domestic net claim on ROW unchanged by investor route", near(sum(e["delta"] for e in res["entries"] if e["route"] == "INVESTOR_FUNDED" and e["inst"] in ("A:CLAIM_ROW", "A:CLAIM_ROW_INV")), 0.0), "claim holder changes only")
chk("V12c A-L invariant unchanged for all routes", all(abs(X.book(acc, [e for e in res["entries"] if e["route"] == rt])[1]) < 1e-9 for rt in ("YEN_DEPOSIT", "INVESTOR_FUNDED")), "")
chk("V12d opening + entries = closing", X.roll_identity(acc, res["entries"], res["accounts"]) < 1e-12, "")
# OFF is a strict no-op
acc = {("ROW", "A:DEP_JPY"): 4.0, ("NFC", "A:CLAIM_ROW"): 10.0, ("ROW", "L:CLAIM_ROW"): 10.0}
cl = [dict(id="c", payee="NFC", due_jpy=10.0)]
res = X.settle_year(acc, cl, ())
chk("OFF keeps accounts and unpaid unchanged (no entries)", res["accounts"] == acc and res["entries"] == [] and near(res["unpaid_total"], 10.0), "")
# trial / commit / discard / duplicate commit
S = X.Session(acc); t1 = S.trial(2030, cl, ("YEN_DEPOSIT",))
chk("trial does not change the session", S.accounts == acc, "")
S.discard(t1); chk("discard keeps the session", S.accounts == acc, "")
S.commit(t1)
try:
    S.commit(S.trial(2030, cl, ("YEN_DEPOSIT",))); dup = False
except RuntimeError:
    dup = True
chk("duplicate commit for the same year rejected", dup, "")
chk("commit changed accounts exactly once", near(S.accounts[("NFC", "A:DEP_JPY")], 4.0), "")
# nothing without a funding source: no auto top-up
res = X.settle_year({("NFC", "A:CLAIM_ROW"): 10.0, ("ROW", "L:CLAIM_ROW"): 10.0}, cl, ("YEN_DEPOSIT", "FX_ASSET", "INVESTOR_FUNDED"))
chk("no funds -> nothing paid (no BOP auto top-up, no reserve sale)", near(res["unpaid_total"], 10.0) and res["entries"] == [], "")
# negative input rejected
bad = 0
for f in (lambda: X.settle_deposit(-1, 1), lambda: X.settle_fx(1, 0, 1), lambda: X.classify_trade_credit(-1, 1), lambda: X.recover_old({2027: 1}, -1)):
    try: f()
    except ValueError: bad += 1
chk("invalid inputs rejected", bad == 4, "")
# random properties
random.seed(20261220); worst = 0.0; ok = True
for _ in range(2000):
    acc = {("ROW", "A:DEP_JPY"): random.uniform(0, 30), ("HH", "A:DEP_JPY"): random.uniform(0, 500), ("ROW", "A:FX_UNITS"): random.uniform(0, 0.5),
           ("FIN", "A:EQUITY"): random.uniform(50, 500), ("FIN", "A:RESERVE"): random.uniform(20, 400), ("FIN", "L:DEP"): random.uniform(100, 1500)}
    dues = [random.uniform(0, 80) for _ in range(random.randint(1, 4))]
    acc[("NFC", "A:CLAIM_ROW")] = sum(dues); acc[("ROW", "L:CLAIM_ROW")] = sum(dues)
    cl = [dict(id=f"c{i}", payee="NFC", due_jpy=d) for i, d in enumerate(dues)]
    routes = tuple(x for x in X.ORDER if random.random() < 0.7)
    pr = dict(fx_rate=random.uniform(100, 200), cap_investor=random.uniform(0, 60), investor_floor=random.uniform(0, 100), fin_assets=random.uniform(1000, 4000))
    res = X.settle_year(acc, cl, routes, pr)
    a = res["accounts"]
    e = X.roll_identity(acc, res["entries"], a); worst = max(worst, e)
    paid = sum(l["paid"] for l in res["lines"])
    ok &= e < 1e-9 and abs(X.book(acc, res["entries"])[1]) < 1e-9 and paid <= sum(dues) + 1e-9
    ok &= a[("ROW", "A:DEP_JPY")] >= -1e-9 and a[("HH", "A:DEP_JPY")] >= pr["investor_floor"] - 1e-9 or a[("HH", "A:DEP_JPY")] == acc[("HH", "A:DEP_JPY")]
    ok &= a[("NFC", "A:CLAIM_ROW")] >= -1e-9 and abs((sum(dues) - paid) - res["unpaid_total"]) < 1e-9
chk("2000 random states: identities, bounds, no negative source, claim conserved", ok, f"max identity error={worst:.2e}")
with open(os.path.join(ROOT, "Results", "Test_Results.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["test", "status", "detail"]); w.writerows(rows)
print("TOTAL", len(rows), "PASS", sum(r[1] == "PASS" for r in rows), "FAIL", sum(r[1] == "FAIL" for r in rows))
sys.exit(0 if all(r[1] == "PASS" for r in rows) else 1)
