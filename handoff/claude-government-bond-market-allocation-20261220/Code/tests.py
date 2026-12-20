import sys, os, json, csv, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import gov_bond_market as G, credit_choice as C
V = json.load(open(os.path.join(HERE, "..", "Data", "Hand_Vectors.json"))); R = []
def t(n, ok, d=""): R.append((n, "PASS" if ok else "FAIL", d)); print("PASS" if ok else "FAIL", n, d)
cl = lambda a, b, tol=1e-9: abs(a - b) <= tol
n = G.funding_need(48.073); p = G.issue_plan(n["net_need"], 44.808); v = V["V1"]
t("T1 funding need / frame-limited offer / above-frame (hand vector)", cl(p["offered"], v["offered"]) and cl(p["above_frame"], v["above_frame"], 1e-9) and n["gross_need"] is None)
t("T1b refinancing unknown stays None; known adds to gross, not to net", G.funding_need(10, refinancing=90)["net_need"] == 10 and G.funding_need(10, refinancing=90)["gross_need"] == 100)
t("T1c drawdown reduces need, floor at 0", G.funding_need(5, asset_drawdown=9)["net_need"] == 0)
r = G.settle_primary(44.808, [G.order("FIN", 0, 0)], rule="FORCED_RESIDUAL")
t("T2 forced residual control absorbs all, balanced entries", cl(r["settled"]["FIN"], 44.808) and r["unabsorbed"] == 0 and G.balanced(r["entries"]))
orders = [G.order("HH", 10, 8), G.order("SS", 5, 5), G.order("FIN", 0, 20, capacity_limit=20.0)]
r = G.settle_primary(44.808, orders, priority=["HH", "SS", "FIN"]); v = V["V3"]
sh = G.shortfall(48.073, r["raised"])
t("T3 voluntary absorption (hand vector)", cl(r["settled"]["HH"], v["HH"]) and cl(r["settled"]["SS"], v["SS"]) and cl(r["settled"]["FIN"], v["FIN"]) and cl(r["raised"], v["raised"]) and cl(r["unabsorbed"], v["unabsorbed"]) and cl(sh["unraised"], v["unraised_need_48.073"]) and G.balanced(r["entries"]))
t("T3b shortfall keeps no automatic funding and lists candidates", sh["automatic_funding"] == 0.0 and len(sh["candidates"]) == 3)
r = G.settle_primary(10, [G.order("BOJ", 100, 100, authority=False)]); t("T4 central-bank auto-underwriting rejected", r["raised"] == 0 and r["rejected"][0][1] == "AUTO_UNDERWRITING_FORBIDDEN")
r = G.settle_primary(10, [G.order("HH", 0, 5)]); t("T4b no confirmed funds rejected (no fictitious funds)", r["raised"] == 0 and r["rejected"][0][1] == "NO_CONFIRMED_FUNDS")
r = G.settle_primary(10, [G.order("HH", 3, 5)]); t("T4c funds cap willingness", cl(r["settled"]["HH"], 3) and cl(r["unabsorbed"], 7))
e = G._entries("HH", "PRIVATE", 6.0); f = G._entries("FIN", "PRIVATE", 6.0)
t("T5 HH purchase transfers deposits (no creation); FIN purchase creates deposit", ("HH", "DEP", "A", -6.0) in e and ("FIN", "DEP", "L", 6.0) not in e and ("FIN", "DEP", "L", 6.0) in f and G.balanced(e) and G.balanced(f))
h = {"FIN": 90.0, "HH": 10.0}; s = G.secondary_sale(h, "FIN", "HH", 10.0, 50.0); v = V["V6"]
t("T6 existing-bond sale moves stock FIN->HH (80/20)", cl(s["q"], 10.0) and cl(s["holders"]["FIN"], 80.0) and cl(s["holders"]["HH"], 20.0))
cp2 = G.coupon_flows(G.secondary_sale({"FIN": 100.0}, "FIN", "HH", 10.0, 50.0)["holders"], 0.00698)
t("T6b coupon on sold 10 goes to HH (0.0698), FIN keeps 0.6282", cl(cp2["pay"]["HH"], v["coupon_HH"]) and cl(cp2["pay"]["FIN"], v["coupon_FIN"]) and G.balanced(s["entries"]))
t("T6c sale limited by seller stock and buyer funds", G.secondary_sale({"FIN": 5.0}, "FIN", "HH", 10.0, 50.0)["q"] == 5.0 and G.secondary_sale({"FIN": 50.0}, "FIN", "HH", 10.0, 2.0)["q"] == 2.0)
r = G.redeem({"FIN": 90.0, "HH": 10.0}, 20.0, 100.0); v = V["V7"]
t("T7 pro-rata redemption (hand vector)", cl(r["holders"]["FIN"], v["FIN_after"]) and cl(r["holders"]["HH"], v["HH_after"]) and cl(r["paid"], v["paid"]))
r = G.redeem({"FIN": 90.0, "HH": 10.0}, 20.0, 15.0)
t("T7b redemption limited by confirmed government cash; unpaid stays outstanding", cl(r["paid"], v["partial_paid"]) and cl(r["unpaid"], v["partial_unpaid"]) and cl(r["holders"]["FIN"], v["partial_FIN"]) and cl(r["holders"]["HH"], v["partial_HH"]))
# shared capacity with domestic loans
def sc(pd, lgd): return [dict(p=1 - pd, recovered=1.0, written_off=0.0), dict(p=pd, recovered=0.0, written_off=lgd)]
loan = {k: C.candidate("L", "DOMESTIC_LOAN_NFC", 30, coupon_rate=r_, coupon_basis=True, scenarios=sc(pd, .5), funding_rate=f_) for k, (r_, f_, pd) in dict(lo=(.005, .001, .02), mid=(.01, 0., .005), hi=(.015, 0., .001)).items()}
oc = [loan["mid"]]; oe = {"L": C.decide(loan["mid"], loan)}
gk = lambda y: dict(price_ratio=1.0, coupon_rate=y, coupon_basis=True, scenarios=sc(0.0, 0.0), funding_rate=0.0)
gcases = {k: gk(.00698) for k in ("lo", "mid", "hi")}
r = G.fin_voluntary(50.0, oc, oe, gcases, cap_liq=10.0, cap_capital=100.0)       # capacity 10/0.2 = 50 units
t("T8 FIN voluntary purchase competes in the same pool: loans first (higher return), gov gets the remainder", cl(r["gov_approved"], 20.0) and r["left_liq"] <= 1e-9, f"gov {r['gov_approved']:.3f}")
r2 = G.fin_voluntary(50.0, oc, oe, {k: gk(.02) for k in ("lo", "mid", "hi")}, 10.0, 100.0)
t("T8b higher evaluation yield flips the rank (gov first), no double use", cl(r2["gov_approved"], 50.0) and sum(a["liq_used"] for a in r2["alloc"]) <= 10.0 + 1e-9)
r3 = G.fin_voluntary(50.0, oc, oe, gcases, 0.0, 100.0); t("T8c zero capacity: voluntary FIN buys nothing (unabsorbed, not forced)", r3["gov_approved"] == 0.0)
S = G.Session(True); S.trial(2030, {}); a = S.commit(); S.trial(2030, {})
try: S.commit(); d = False
except RuntimeError: d = True
t("T9 trial/commit and duplicate-commit rejection", a and d)
S = G.Session(True); S.trial(1, 1); S.discard(); t("T9b discard", S.committed == {})
S = G.Session(False); S.trial(1, 1); t("T9c OFF preserves state", S.commit() is False and S.committed == {})
random.seed(20261220); bad = 0
for i in range(3000):
    off = random.random() * 60; os_ = [G.order(b, random.random() * 30, random.random() * 30, authority=random.random() > .1, capacity_limit=random.random() * 40 if b == "FIN" else None) for b in ("HH", "SS", "NFC", "FIN", "BOJ")]
    for rule in ("VOLUNTARY", "FORCED_RESIDUAL"):
        r = G.settle_primary(off, os_, rule=rule, priority=["HH", "SS", "NFC", "FIN", "BOJ"])
        if r["raised"] > off + 1e-9 or not G.balanced(r["entries"]) or any(v < -1e-12 for v in r["settled"].values()) or r["unabsorbed"] < -1e-12: bad += 1
        if rule == "VOLUNTARY":
            for b, q in r["settled"].items():
                o = next(x for x in os_ if x["buyer"] == b)
                if q > o["willing"] + 1e-9 or (b != "FIN" and q > o["funds"] + 1e-9) or (b == "BOJ" and not o["authority"]): bad += 1
            if abs(r["raised"] + r["unabsorbed"] - off) > 1e-9: bad += 1
t("T10 3000 random order books x2 rules: raised<=offer, funds/willingness/authority limits, double entry balanced", bad == 0, f"violations {bad}")
with open(os.path.join(HERE, "..", "Results", "Test_Results.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["test", "status", "detail"]); w.writerows(R)
print("TOTAL", len(R), "PASS", sum(r[1] == "PASS" for r in R), "FAIL", sum(r[1] == "FAIL" for r in R))
