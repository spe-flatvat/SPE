"""Hand vectors fixed BEFORE first run of convdiag.py. usage: python3 -I -B tests_cd.py"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import convdiag as D
n = ok = 0
def t(name, got, exp, tol=1e-9):
    global n, ok; n += 1
    good = (got == exp) if (exp is None or isinstance(exp, (bool, str, dict, tuple, list)) or exp == float('inf')) else (got is not None and abs(got - exp) <= tol)
    if good: ok += 1
    else: print("FAIL", name, got, exp)
def raises(name, fn):
    global n, ok; n += 1
    try: fn()
    except ValueError: ok += 1; return
    except Exception as e: print("FAIL wrong exc", name, repr(e)); return
    print("FAIL no raise", name)
# residual statistics
s = D.residual_stats([0.0, -3.0, 2.0]); t("r1 max", s["max_abs"], 3.0); t("r2 argmax", s["argmax"], 1); t("r3 l2", s["l2"], math.sqrt(13.0)); t("r4 empty", D.residual_stats([])["max_abs"], 0.0); raises("r5 nan", lambda: D.residual_stats([float("nan")]))
t("r6 above tol", D.components_above([1e-9, 5e-8, -2e-5], 1e-8), [1, 2])
# history classification, tol 1e-8
conv = [[1.0], [0.1], [1e-9]]; t("h1 converged", D.classify_history(conv, 1e-8)["label"], "CONVERGED")
stall = [[1e-4, 1e-3 / (k + 1)] for k in range(20)]; stall = [[1e-4, 1e-9] for k in range(20)]; t("h2 stalled", D.classify_history(stall, 1e-8)["label"], "STALLED_AT_NONZERO")
cyc = [[8.0, 6.0], [4.0, 2.0]] * 6; t("h3 cycle", D.classify_history(cyc, 1e-8)["label"], "CYCLE"); t("h4 period", D.classify_history(cyc, 1e-8)["period"], 2)
slow = [[1e-3 * (0.99 ** k)] for k in range(40)]; r = D.classify_history(slow, 1e-8); t("h5 slow", r["label"], "SLOW_MONOTONE"); t("h6 projected iterations", r["projected"] is not None and 1100 < r["projected"] < 1300, True)
div = [[1e-3 * (1.05 ** k)] for k in range(30)]; t("h7 diverging", D.classify_history(div, 1e-8)["label"], "DIVERGING")
raises("h8 empty history", lambda: D.classify_history([], 1e-8)); t("h9 stalled components", D.classify_history([[1e-4, 2e-6 * (0.999 ** k)] for k in range(40)], 1e-8)["stationary_max_component"], True)
t("h10 drifting max component is not stalled", D.classify_history([[1e-4 * (0.9 ** k)] for k in range(40)], 1e-8)["label"], "SLOW_MONOTONE")
# projected iterations
t("p1", D.projected_iterations([1e-4, 1e-4 * 0.5], 1e-8), math.ceil(math.log(1e-8 / 5e-5) / math.log(0.5))); t("p2 flat", D.projected_iterations([1e-4, 1e-4], 1e-8), None); t("p3 already", D.projected_iterations([1.0, 1e-9], 1e-8), 0)
# projection onto a bound leaves a stationary nonzero residual
t("q1 projected iteration residual", D.projected_scalar_history(1.0001, 0.0, 1.0, 0.5, 20)[-1], 1e-4, 1e-12)
# conserved sums across branches (rows = branches, cols = variables)
S = [[45.77, 96.48, 52.12], [43.46, 98.88, 52.12], [42.83, 99.54, 52.12]]
c = D.conserved_sum(S, [0, 1]); t("c1 sum spread", c["sum_spread"], 142.37 - 142.25, 1e-9); t("c2 component spread", c["max_component_spread"], 99.54 - 96.48, 1e-9); t("c3 ratio", c["ratio"], (142.37 - 142.25) / (99.54 - 96.48), 1e-9)
t("c4 single branch", D.conserved_sum([[1.0, 2.0]], [0, 1])["sum_spread"], 0.0); raises("c5 bad index", lambda: D.conserved_sum(S, [5]))
# cash split system: p=min(D,max(0,F-i)), i=min(I,max(0,F-p))
t("s1 unique when funds suffice", D.split_solutions(20.0, 8.0, 6.0), (8.0, 8.0, True)); t("s2 family", D.split_solutions(10.0, 8.0, 6.0), (4.0, 8.0, False)); t("s3 zero funds", D.split_solutions(0.0, 8.0, 6.0), (0.0, 0.0, True))
t("s4 funds below due only", D.split_solutions(5.0, 8.0, 0.0), (5.0, 5.0, True)); t("s5 exact", D.split_solutions(14.0, 8.0, 6.0), (8.0, 8.0, True)); raises("s6 negative", lambda: D.split_solutions(-1.0, 1.0, 1.0))
t("s7 contract-first diagnostic", D.split_contract_first(10.0, 8.0, 6.0), (8.0, 2.0)); t("s8 contract-first short", D.split_contract_first(5.0, 8.0, 6.0), (5.0, 0.0))
t("s9 investment-first diagnostic", D.split_investment_first(10.0, 8.0, 6.0), (4.0, 6.0))
# iteration of the split map from different starts (F=10, D=8, I=6)
t("i1 Jacobi from (0,0) cycles", D.split_iterate(10.0, 8.0, 6.0, 0.0, 0.0, 1.0, 4), [(8.0, 6.0), (4.0, 2.0), (8.0, 6.0), (4.0, 2.0)])
t("i2 damped from (0,0)", D.split_iterate(10.0, 8.0, 6.0, 0.0, 0.0, 0.5, 60)[-1], (5.5, 4.5)); t("i3 damped from (8,0)", D.split_iterate(10.0, 8.0, 6.0, 8.0, 0.0, 0.5, 80)[-1], (8.0, 2.0))
a, b = D.split_iterate(10.0, 8.0, 6.0, 0.0, 0.0, 0.5, 60)[-1], D.split_iterate(10.0, 8.0, 6.0, 8.0, 0.0, 0.5, 80)[-1]; t("i4 both satisfy p+i=F", (round(sum(a), 9), round(sum(b), 9)), (10.0, 10.0)); t("i5 initial-dependence", abs(a[0] - b[0]) > 1.0, True)
raises("i6 bad omega", lambda: D.split_iterate(10.0, 8.0, 6.0, 0.0, 0.0, 0.0, 4))
# finite-difference Jacobian and local map
f1 = lambda x: [2.0 * x[0] + x[1], x[0] - 3.0 * x[1]]
J = D.jacobian_fd(f1, [1.0, 1.0], 1e-6); t("j1", [[round(v, 6) for v in r] for r in J], [[2.0, 1.0], [1.0, -3.0]])
sv = D.singular_values([[1.0, 1.0], [1.0, 1.0]]); t("j2 rank deficient min sv", abs(sv[-1]) < 1e-12, True); t("j3 max sv", sv[0], 2.0, 1e-12); t("j4 cond infinite", D.condition_number([[1.0, 1.0], [1.0, 1.0]]), float("inf")); t("j5 cond identity", D.condition_number([[1.0, 0.0], [0.0, 1.0]]), 1.0)
nd = D.null_direction([[1.0, 1.0], [1.0, 1.0]]); t("j6 null direction", (round(abs(nd[0]), 9), round(abs(nd[1]), 9)), (round(2 ** -0.5, 9), round(2 ** -0.5, 9)))
# kink: |x| has one-sided Jacobians -1 and +1 at 0; smooth map has none
t("k1 kink gap", D.kink_gap(lambda x: [abs(x[0])], [0.0], 1e-6), 2.0, 1e-9); t("k2 smooth", D.kink_gap(lambda x: [x[0] ** 2], [1.0], 1e-6), 0.0, 1e-5)
# cash-split residual map is rank deficient on the family interior
rm = lambda x: [x[0] - min(8.0, max(0.0, 10.0 - x[1])), x[1] - min(6.0, max(0.0, 10.0 - x[0]))]
Jm = D.jacobian_fd(rm, [5.5, 4.5], 1e-6); t("m1 family interior is singular", D.condition_number(Jm) > 1e8, True); t("m2 residual zero on family", max(abs(v) for v in rm([5.5, 4.5])), 0.0)
t("m3 singular directions along (1,-1)", (round(abs(D.null_direction(Jm)[0]), 6), round(abs(D.null_direction(Jm)[1]), 6)), (round(2 ** -0.5, 6), round(2 ** -0.5, 6)))
# accounting identity check: closing = opening + sources - uses
t("a1 identity", D.cash_identity_gap(10.0, 3.0, 20.0, 4.0, 25.0, 4.0), 0.0); t("a2 identity gap", D.cash_identity_gap(10.0, 3.0, 20.0, 4.0, 25.0, 5.0), -1.0)
# original residual re-evaluation of a candidate must stay inside the original tolerance
t("g1 accept", D.accept_candidate([1e-9, -5e-9], 1e-8, True), True); t("g2 reject residual", D.accept_candidate([2e-8], 1e-8, True), False); t("g3 reject branch change", D.accept_candidate([1e-9], 1e-8, False), False); t("g4 tolerance not loosened", D.accept_candidate([1.0000001e-8], 1e-8, True), False)
# constant-velocity creep detection (neutral mode)
t("v1 ramp", D.drift_velocity([10.0 + 0.5 * k for k in range(30)]), (0.5, True)); t("v2 geometric is not a ramp", D.drift_velocity([0.9 ** k for k in range(30)])[1], False); t("v3 flat", D.drift_velocity([3.0] * 20), (0.0, False)); t("v4 short series", D.drift_velocity([1.0, 2.0]), (1.0, False))
t("v5 decreasing ramp", D.drift_velocity([5.0 - 0.25 * k for k in range(20)]), (-0.25, True))
# chattering: constant-size steps with switching sign
t("w1 chatter", D.chatter_stats([0.0, 1.0, 0.0, -1.0, -2.0]), (1.0, 0.0, 1, -2.0)); g = D.chatter_stats([1.0, 0.5, 0.25, 0.125]); t("w2 geometric mean", g[0], 0.875 / 3, 1e-12); t("w3 geometric spread", g[1], (0.5 - 0.125) / (0.875 / 3), 1e-9); t("w4 geometric signs", (g[2], g[3]), (0, -0.875), 1e-12)
t("w5 short", D.chatter_stats([1.0, 2.0]), None); t("w6 flat", D.chatter_stats([2.0, 2.0, 2.0]), (0.0, 0.0, 0, 0.0))
print(f"tests {ok}/{n}"); sys.exit(0 if ok == n else 1)
