import sys, os, json, csv
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fin_sector as F, credit_loss as C
V = json.load(open(os.path.join(HERE, "..", "Data", "Hand_Vectors.json"))); R = []
def t(n, ok, d=""): R.append((n, "PASS" if ok else "FAIL", d)); print("PASS" if ok else "FAIL", n, d)
cl = lambda a, b, tol=1e-9: abs(a - b) <= tol
v = V["V1_roll"]; t("T1 roll: open + accrued + acquired - transferred - repaid - extinguished = close (V1)", cl(C.roll(v["open"], v["accrued"], v["acquired"], v["transferred"], v["repaid"], v["extinguished"]), v["close"]))
try: C.roll(10, 0, 0, 20, 0, 0); ok = False
except ValueError: ok = True
t("T1b roll refuses a negative closing balance", ok)
v = V["V2_valuation"]; r = C.valuation(v["face"], v["overdue"], v["recovery_rate"]); t("T2 valuation: recoverable, provision, book net (V2)", cl(r["recoverable"], v["recoverable"]) and cl(r["provision"], v["provision"]) and cl(r["book_net"], v["book_net"]))
r = C.valuation(100, 40, None); t("T2b unidentified recovery is flagged, not zero-risk and not zero-recovery", r["status"] == v["unidentified_status"] and r["provision"] is None and cl(r["book_net"], 100))
v = V["V3_provision_equity"]; r = C.provision_effect(v["equity"], v["provision_before"], v["provision_after"]); r2 = C.provision_effect(v["equity"], v["provision_before"], v["reversal_provision_after"])
t("T3 provision lowers equity, reversal raises it, cash never moves (V3)", cl(r["equity_after"], v["equity_after"]) and cl(r2["equity_after"], v["equity_after_reversal"]) and r["cash_change"] == 0 == r2["cash_change"])
v = V["V4_writeoff"]; r = C.writeoff(v["face"], v["provision"], v["writeoff"], "court-approved restructuring", ["creditor claim", "debtor liability", "equity"])
t("T4 write-off uses the provision first: no double loss (V4)", cl(r["loss_realised"], v["loss_realised"]) and cl(r["provision_used"], v["provision_used"]) and cl(r["creditor_claim_after"], v["creditor_claim_after"]) and cl(r["debtor_liability_after"], v["debtor_liability_after"]))
for args, msg in (((50, 20, 30, "", ["x"]), v["no_basis_error"]), ((50, 20, 30, "b", []), "NO_COUNTERPART"), ((50, 20, 60, "b", ["x"]), "WRITEOFF_EXCEEDS_FACE")):
    try: C.writeoff(*args); ok = False
    except ValueError as e: ok = str(e) == msg
    t(f"T4b extinction refused: {msg}", ok)
v = V["V5_credit_capacity"]; r = C.credit_capacity(v["capital"], v["liquidity"], v["cap_coef"], v["liq_coef"]); r2 = C.credit_capacity(v["capital"], v["liquidity"], v["cap_coef"], v["liq_coef"], provision=v["provision"])
t("T5 credit capacity: the smaller of capital- and liquidity-based capacity binds; provision lowers the capital side only (V5)", cl(r["by_capital"], v["by_capital"]) and cl(r["by_liquidity"], v["by_liquidity"]) and cl(r["capacity"], v["capacity"]) and r["binding"] == v["binding"] and cl(r2["by_capital"], 250) and cl(r2["capacity"], 50) and r2["binding"] == v["binding_after"])
v = V["V6_age"]; t("T6 age buckets (V6)", [C.age_bucket(o, v["year"]) for o in v["origins"]] == v["buckets"])
v = V["V7_fifo"]; r = C.fifo_cohorts({int(k): x for k, x in v["net_increase"].items()}, v["stock_close"]); t("T7 FIFO proxy cohorts (V7)", all(cl(r[int(k)], x) for k, x in v["buckets_by_origin"].items()))
h = C.HolderRegister(); h.register("c1", "FIN"); h.register("c2", "FIN")
try: h.register("c1", "ROW"); ok = False
except RuntimeError: ok = True
t("T8 a claim has one current holder; the old seller is not credited with recovery (V8)", ok and h.recovery_payee("c1") == V["V8_transfer"]["seller"])
v = V["V9_entries"]; b = F.new_book(); F.set_(b, "NFC", "DEP", "A", 20.0)
b = F.post(b, C.accrue_entries(v["accrue"], "HH", "NFC"), allow_negative=True); b = F.post(b, C.pay_entries(v["pay"], "HH", "NFC"), allow_negative=True); b = F.post(b, C.provision_entries(v["provision"], "HH"), allow_negative=True)
t("T9 accrue / pay / provision entries (V9): receivable = payable, cash only on payment, provision touches no cash", cl(F.get(b, "HH", "RECV", "A"), 5) and cl(F.get(b, "NFC", "PAYB", "L"), 5) and cl(F.get(b, "HH", "DEP", "A"), 3) and cl(F.get(b, "NFC", "DEP", "A"), 17) and cl(F.get(b, "HH", "PROV", "A"), -1.5) and cl(F.get(b, "HH", "EQ", "L"), -1.5))
try: F.post(F.new_book(), C.pay_entries(3, "HH", "NFC")); ok = False
except ValueError: ok = True
t("T9b payment above the debtor's deposit refused (no fictitious funds)", ok)
v = V["V10_threshold"]; r = C.threshold_jump(lambda x: max(0.0, 10 - x), v["x"], v["eps"]); t("T10 threshold jump of a floored map (V10)", cl(r["left"], v["jump_left"]) and cl(r["right"], v["jump_right"]) and (r["jump"] > 0.1) == (not v["continuous"]))
m = C.multi_start(lambda x: 0.5 * x + 1.0, [0.0, 10.0, -5.0]); t("T11 multi-start: a contraction has one limit (2.0)", m["distinct_limits"] == [2.0] and not m["multiple"])
m = C.multi_start(lambda x: 1.0 if x > 0.5 else 0.0, [0.2, 0.8]); t("T11b multi-start: a regime-switch map has two limits", m["multiple"] and m["distinct_limits"] == [0.0, 1.0])
m = C.multi_start(lambda x: 1.0 - x, [0.2], max_iter=50); t("T11c multi-start: a 2-cycle is reported as non-convergent", m["n_unconverged"] == 1)
Q = C.Session(True); Q.trial(2030, {}); a = Q.commit(); Q.trial(2030, {})
try: Q.commit(); d = False
except RuntimeError: d = True
t("T12 trial/commit and duplicate commit rejection", a and d)
Q = C.Session(True); Q.trial(1, 1); Q.discard(); t("T12b discard", Q.committed == {})
Q = C.Session(False); Q.trial(1, 1); t("T12c OFF preserves state", Q.commit() is False and Q.committed == {})
import random; random.seed(20261220); bad = 0
for i in range(500):
    o, a, q, tr, rp, ex = (random.random() * 50 for _ in range(6))
    try: c = C.roll(o, a, q, tr, rp, ex); bad += abs(c - (o + a + q - tr - rp - ex)) > 1e-9
    except ValueError: bad += (o + a + q - tr - rp - ex) >= -1e-9
    face = random.random() * 100; prov = random.random() * face; amt = random.random() * face
    w = C.writeoff(face, prov, amt, "b", ["x"]); bad += abs(w["loss_realised"] + w["provision_used"] - amt) > 1e-9 or w["loss_realised"] < -1e-12
t("T13 500 random cases: roll identity, and loss + provision used = write-off", bad == 0, f"violations {bad}")
with open(os.path.join(HERE, "..", "Results", "Test_Results.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["test", "status", "detail"]); w.writerows(R)
print("TOTAL", len(R), "PASS", sum(r[1] == "PASS" for r in R), "FAIL", sum(r[1] == "FAIL" for r in R))
