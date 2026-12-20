import sys, os, json, csv, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import credit_choice as C
V = json.load(open(os.path.join(HERE, "..", "Data", "Hand_Vectors.json")))
R = []
def t(name, ok, detail=""):
    R.append((name, "PASS" if ok else "FAIL", detail)); print("PASS" if ok else "FAIL", name, detail)
close = lambda a, b, tol=1e-12: abs(a - b) <= tol
def sc(pd, lgd): return [dict(p=1 - pd, recovered=1.0, written_off=0.0, within_horizon=True), dict(p=pd, recovered=0.0, written_off=lgd, within_horizon=True)]
loan = C.candidate("A", "DOMESTIC_LOAN_NFC", 30, coupon_rate=0.01, coupon_basis=True, scenarios=sc(0.005, 0.5), funding_rate=0.001)
e = C.evaluate(loan); v = V["V1_loan"]
t("T1 loan expected profit/per-liquidity/cash (hand vector)", close(e["profit_annual"], v["profit_annual"]) and close(e["per_liq"], v["per_liq"]) and close(e["cash_annual"], v["cash_annual"]), f"{e['profit_annual']:.6f}")
t("T1b principal recovery is cash, not profit", e["cash_annual"] - e["profit_annual"] > 0.19)
ext_u = C.candidate("U", "EXTERNAL_CLAIM", 20, funding_rate=0.001, scenarios=None)
e2 = C.evaluate(ext_u); v = V["V2_ext_unknown"]
t("T2 unknown recovery = carry cost only (not zero risk, not loss)", close(e2["profit_annual"], v["profit_annual"]) and e2["exp_writeoff"] == 0 and e2["status"] == "UNKNOWN_RECOVERY")
d = C.decide(ext_u, dict(lo=ext_u, mid=ext_u, hi=ext_u))
t("T2b unknown claim declined with NEGATIVE_EXPECTED_RETURN", (not d["ok"]) and d["reason"] == "NEGATIVE_EXPECTED_RETURN")
sce = [dict(p=.5, recovered=1.0, written_off=0.0, within_horizon=True), dict(p=.5, recovered=0.0, written_off=0.0, within_horizon=False)]
ext_c = C.candidate("B", "EXTERNAL_CLAIM", 20, price_ratio=0.9, funding_rate=0.001, scenarios=sce)
e3 = C.evaluate(ext_c); v = V["V3_ext_central"]
t("T3 discounted claim central scenario (hand vector)", close(e3["profit_annual"], v["profit_annual"]) and close(e3["per_liq"], v["per_liq"]), f"{e3['profit_annual']:.6f}")
ev = {"A": C.decide(loan, dict(lo=loan, mid=loan, hi=loan)), "B": C.decide(ext_c, dict(lo=ext_c, mid=ext_c, hi=ext_c))}
a, L, K = C.allocate([loan, ext_c], ev, 10, 1000); m = {x["id"]: x["approved"] for x in a}
t("T4 allocation cap 10 (hand vector)", close(m["B"], 20) and close(m["A"], 30) and close(L, 0.0, 1e-9), str(m))
a, L, K = C.allocate([loan, ext_c], ev, 8, 1000); m = {x["id"]: x["approved"] for x in a}
t("T4b return order cap 8 (ranking reversal vs fixed)", close(m["B"], 20) and close(m["A"], 20) and close(L, 0, 1e-9), str(m))
a, L, K = C.allocate([loan, ext_c], ev, 8, 1000, order="FIXED", fixed_order=["DOMESTIC_LOAN_NFC", "EXTERNAL_CLAIM"]); m = {x["id"]: x["approved"] for x in a}
t("T4c fixed order domestic-first cap 8 (hand vector)", close(m["A"], 30) and close(m["B"], 10) and close(L, 0, 1e-9), str(m))
a, L, K = C.allocate([loan, ext_c], ev, 8, 1000, order="FIXED", fixed_order=["EXTERNAL_CLAIM", "DOMESTIC_LOAN_NFC"]); m = {x["id"]: x["approved"] for x in a}
t("T4d fixed order external-first cap 8", close(m["B"], 20) and close(m["A"], 20), str(m))
a, L, K = C.allocate([loan, ext_u], {"A": ev["A"], "U": d}, 10, 1000); m = {x["id"]: x for x in a}
t("T5 negative expected return declined, no capacity consumed", m["U"]["approved"] == 0 and m["U"]["reason"] == "NEGATIVE_EXPECTED_RETURN" and close(L, 4.0, 1e-9))
a, L, K = C.allocate([loan, ext_u], {"A": ev["A"], "U": d}, 10, 1000, order="FIXED", fixed_order=["EXTERNAL_CLAIM", "DOMESTIC_LOAN_NFC"]); m = {x["id"]: x for x in a}
t("T5b fixed (current) order ignores return, labelled", m["U"]["approved"] == 20 and "FIXED_ORDER_IGNORES_RETURN" in m["U"]["reason"])
# tie rule
c1 = C.candidate("z", "DOMESTIC_LOAN_NFC", 5, coupon_rate=0.01, coupon_basis=True, scenarios=sc(0.01, 0.5), maturity_years=3)
c2 = C.candidate("a", "DOMESTIC_LOAN_NFC", 5, coupon_rate=0.01, coupon_basis=True, scenarios=sc(0.01, 0.5), maturity_years=None)
c3 = C.candidate("m", "DOMESTIC_LOAN_NFC", 5, coupon_rate=0.01, coupon_basis=True, scenarios=sc(0.01, 0.5), maturity_years=3)
evs = {c["id"]: C.decide(c, dict(lo=c, mid=c, hi=c)) for c in (c1, c2, c3)}
a, L, K = C.allocate([c1, c2, c3], evs, 100, 1000); t("T6 tie rule: known maturity first, then id; unknown last", [x["id"] for x in a] == ["m", "z", "a"], str([x["id"] for x in a]))
a2, _, _ = C.allocate([c3, c2, c1], evs, 100, 1000); t("T6b ranking independent of input order", [x["id"] for x in a] == [x["id"] for x in a2])
s = C.sale_value(40, 30, 39, 0.007, 0.0425); v = V["V6_sale"]
t("T7 bond sale finite and valued (hand vector)", close(s["q"], v["q"]) and close(s["capacity_released"], v["released"]) and close(s["forgone_income"], v["forgone"], 1e-12) and close(s["capacity_value"], v["value"]) and close(s["net"], v["net"]) and s["approve"])
t("T7b sale rejected when capacity value < forgone coupon", not C.sale_value(40, 40, 39, 0.007, 0.005)["approve"])
t("T7c sale limited by sale cap and HH headroom", C.sale_value(40, 100, 39, 0.007, 0.01)["q"] == 39 and C.sale_value(40, 0, 39, 0.007, 0.01)["q"] == 0)
cb = C.candidate("A", "DOMESTIC_LOAN_NFC", 30, coupon_rate=0.01, coupon_basis=True, scenarios=sc(0.005, 0.5), funding_rate=0.001)
a, L, K = C.allocate([cb], {"A": ev["A"]}, 1000, 0.371); v = V["V9_capital"]
t("T8 capital constraint binds (hand vector)", close(a[0]["approved"], v["approved"], 1e-9) and a[0]["reason"].startswith("PARTIAL_CAPITAL") and close(a[0]["cap_used"], v["cap_used"], 1e-9), a[0]["reason"])
cl = C.candidate("L", "DOMESTIC_LOAN_NFC", 30, coupon_rate=0.01, coupon_basis=True, scenarios=sc(0.005, 0.5), borrower_limit=7)
a, L, K = C.allocate([cl], {"L": C.decide(cl, dict(lo=cl, mid=cl, hi=cl))}, 1000, 1000); t("T8b borrower limit binds", close(a[0]["approved"], 7) and a[0]["reason"].startswith("PARTIAL_BORROWER"))
t("T8c zero capacity rejects", C.allocate([loan], {"A": ev["A"]}, 0.0, 1000)[0][0]["reason"] == "REJECT_LIQUIDITY")
dv = C.candidate("D", "EXTERNAL_CLAIM", 10, coupon_rate=0.05, coupon_basis=False, scenarios=None)
t("T9 dividend receivable earns no automatic yield (no contract basis)", C.evaluate(dv)["coupon"] == 0.0)
t("T10 HH purchase gate: security return below deposit => 0", C.hh_securities_purchase(1000, .05, .005, .006) == 0.0 and close(C.hh_securities_purchase(1000, .05, .007, .006), 50.0))
t("T10b HH purchase zero without headroom", C.hh_securities_purchase(0, .05, .01, .0) == 0.0)
# Session
S = C.Session(True); S.trial(2030, []); ok1 = S.commit(); S.trial(2030, [])
try: S.commit(); dup = False
except RuntimeError: dup = True
t("T11 trial/commit and duplicate-commit rejection", ok1 and dup)
S = C.Session(True); S.trial(2031, [1]); S.discard(); t("T11b discard leaves nothing", S.committed == {})
S = C.Session(False); S.trial(2032, [1]); t("T11c OFF preserves state", S.commit() is False and S.committed == {})
# randomized invariants
random.seed(20261220); worst = 0.0; bad = 0
for i in range(2000):
    cs = []; evs = {}
    for j in range(random.randint(1, 6)):
        kind = random.choice(C.KINDS); pd = random.random() * 0.05
        c = C.candidate(f"c{j}", kind, random.random() * 50, price_ratio=0.8 + 0.2 * random.random(), coupon_rate=random.random() * 0.02, coupon_basis=random.random() < .7,
                        scenarios=None if random.random() < .3 else sc(pd, random.random()), funding_rate=random.random() * 0.003, borrower_limit=random.random() * 60)
        cs.append(c); evs[c["id"]] = C.decide(c, dict(lo=c, mid=c, hi=c))
    capL = random.random() * 30; capK = random.random() * 3
    for order in ("RETURN", "FIXED"):
        a, L, K = C.allocate(cs, evs, capL, capK, order=order, fixed_order=["EXTERNAL_CLAIM", "DOMESTIC_LOAN_NFC"])
        ul = sum(x["liq_used"] for x in a); uk = sum(x["cap_used"] for x in a)
        worst = max(worst, ul - capL, uk - capK)
        if ul > capL + 1e-9 or uk > capK + 1e-9 or any(x["approved"] > x["requested"] + 1e-9 or x["approved"] < 0 for x in a): bad += 1
        b, _, _ = C.allocate(list(reversed(cs)), evs, capL, capK, order=order, fixed_order=["EXTERNAL_CLAIM", "DOMESTIC_LOAN_NFC"])
        if [x["id"] for x in a] != [x["id"] for x in b] or [round(x["approved"], 9) for x in a] != [round(x["approved"], 9) for x in b]: bad += 1
t("T12 2000 random sets x2 orders: no double use of shared capacity, order-independent", bad == 0, f"violations {bad}, max overuse {worst:.2e}")
with open(os.path.join(HERE, "..", "Results", "Test_Results.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["test", "status", "detail"]); w.writerows(R)
print("TOTAL", len(R), "PASS", sum(r[1] == "PASS" for r in R), "FAIL", sum(r[1] == "FAIL" for r in R))
