"""Hand-vector tests.  Expected values were derived BY HAND and written before tx_bridge.py was first executed."""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tx_bridge as T
res = []
def ok(name, cond, detail=""): res.append((name, bool(cond), detail))
def near(a, b, t=1e-9): return a is not None and abs(a - b) <= t
ok("T1 deflator 200/100 = 2", near(T.deflator(200, 100), 2.0) and T.deflator(1, 0) is None and T.deflator(None, 1) is None)
pv = T.price_volume(100, 100, 110.25, 105)
ok("T2 price/volume: 5 + 5 + 0.25 = 10.25", near(pv["volume"], 5) and near(pv["price"], 5) and near(pv["cross"], .25) and near(pv["volume"] + pv["price"] + pv["cross"], pv["total"]))
ok("T3 real proxy 105 / 1.05 = 100", near(T.real_proxy(105, 1.05), 100) and T.real_proxy(1, 0) is None)
ok("T4 elasticity ln1.01/ln1.03 = 0.336628", near(T.implied_elasticity(100, 101, 1000, 1030), 0.336628, 1e-6) and T.implied_elasticity(100, 101, 1000, 1000) is None)
ok("T5 financing residual 10-12+1 = -1", near(T.financing_residual(10, -12, 1), -1) and T.financing_residual(None, 1, 1) is None)
ok("T6 branch", T.branch(100, 100) == "CAPACITY" and T.branch(99, 100) == "DEMAND" and T.branch(101, 100) == "INVALID_REAL_ABOVE_CAPACITY" and T.branch(None, 1) is None)
ok("T7 PB non-tax residual 14-10 = 4", near(T.pb_nontax_residual(14, 10), 4) and T.pb_nontax_residual(None, 1) is None)
ok("T8 other tax residual 100-40-20-30 = 10", near(T.other_tax_residual(100, 40, 20, 30), 10))
ok("T9 ratio guards zero", T.ratio(1, 0) is None and near(T.ratio(1, 4), .25))
ok("T10 exact identity for a price fall with volume rise: N 100->94 (Y 100->101, P 1->0.930693)", near(sum(v for k, v in T.price_volume(100, 100, 94, 101).items() if k != "total"), -6.0, 1e-9))
ok("T11 static yield 0.30x100 + 0.20x10 = 32", near(T.static_yield(100, 10), 32) and T.static_yield(None, 1) is None)
ok("T12 log ratio ln(110/100) = 0.0953102", near(T.log_ratio(110, 100), 0.0953102, 1e-6) and T.log_ratio(0, 1) is None)
ok("T13 feedback effect: actual 48.5 - static 55.0 = -6.5", near(T.feedback_effect(48.5, 55.0), -6.5) and T.feedback_effect(None, 1) is None)
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Results", "Test_Results.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["name", "result", "detail"])
    for n, c, d in res: w.writerow([n, "PASS" if c else "FAIL", d])
bad = [n for n, c, _ in res if not c]
print(f"{len(res)-len(bad)}/{len(res)} PASS"); [print("FAIL", n) for n in bad]
sys.exit(1 if bad else 0)
