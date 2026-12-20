import sys, os, json, csv
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import diag as D
V = json.load(open(os.path.join(HERE, "..", "Data", "Hand_Vectors.json"))); R = []
def t(n, ok, d=""): R.append((n, "PASS" if ok else "FAIL", d)); print("PASS" if ok else "FAIL", n, d)
cl = lambda a, b, tol=1e-9: abs(a - b) <= tol
v = V["V1_factorial"]; r = D.factorial_2x2(v["c1e0"], v["c1e1"], v["c2e0"], v["c2e1"]); t("T1 2x2 factorial effects and interaction (V1)", all(cl(r[k], v[k]) for k in r) and cl(r["interaction"], r["C_at_E1"] - r["C_at_E0"]))
v = V["V2_first_year"]; d = {int(k): x for k, x in v["diff"].items()}; t("T2 first divergence year at two declared tolerances (V2)", D.first_year(d, v["tol_small"]) == v["first_small"] and D.first_year(d, v["tol_large"]) == v["first_large"])
v = V["V3_switch"]; s = {int(k): x for k, x in v["series"].items()}; t("T3 regime-switch years from year-on-year jumps (V3)", D.switch_years(s, v["thr"]) == v["years"])
v = V["V4_cumulative"]; c = D.cumulative({int(k): x for k, x in v["s"].items()}); t("T4 cumulative (V4)", all(cl(c[int(k)], x) for k, x in v["cum"].items()))
v = V["V5_mass"]; t("T5 claim mass balance (V5)", cl(D.mass_balance(v["open"], v["acquired"], v["recovered"], v["valuation"], v["writeoff"]), v["close"]))
v = V["V6_window"]; s = {int(k): x for k, x in v["s"].items()}; w = D.window_sum(s, v["y0"], v["y1"]); t("T6 window sum and share (V6)", cl(w, v["sum"]) and cl(D.share(w, sum(s.values())), v["share"]))
t("T7 NaN-safe differences", D.diff_series({1: 2.0, 2: float("nan")}, {1: 1.0, 2: 1.0}) == {1: 1.0})
t("T8 factorial additivity: C1e1 = C1e0 + E_at_C1", cl(D.factorial_2x2(5, 8, 2, 3)["E_at_C1"] + 5, 8))
with open(os.path.join(HERE, "..", "Results", "Test_Results.csv"), "w", newline="") as f:
    w_ = csv.writer(f); w_.writerow(["test", "status", "detail"]); w_.writerows(R)
print("TOTAL", len(R), "PASS", sum(r[1] == "PASS" for r in R), "FAIL", sum(r[1] == "FAIL" for r in R))
