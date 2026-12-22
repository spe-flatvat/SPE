"""Hand vectors fixed BEFORE first run. usage: python3 -I -B tests.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fixedpoint as F, fundalloc as A
n = 0; ok = 0
def t(name, got, exp, tol=1e-12):
    global n, ok; n += 1
    good = (got == exp) if not isinstance(exp, float) or got is None else abs(got - exp) <= tol
    if isinstance(exp, float) and got is None: good = False
    if good: ok += 1
    else: print("FAIL", name, got, exp)
def raises(name, fn, exc=ValueError):
    global n, ok; n += 1
    try: fn()
    except exc: ok += 1; return
    except Exception as e: print("FAIL wrong exc", name, e); return
    print("FAIL no raise", name)
# --- existing_rule (hand: paid=min(due,funds); internal=max(0,op-paid); request=wanted-internal; approved=min(request,cap)) ---
r = A.existing_rule(56.0, 91.0, 92.0, 133.0, 0.5); t("e1 paid", r["paid"], 91.0); t("e1 internal", r["internal"], 0.0); t("e1 req", r["request"], 133.0); t("e1 inv", r["investment"], 0.5); t("e1 short", r["shortfall"], 132.5)
r = A.existing_rule(100.0, 40.0, 30.0, 80.0, 10.0); t("e2 paid=funds", r["paid"], 30.0); t("e2 deferred", r["deferred"], 10.0); t("e2 internal", r["internal"], 70.0); t("e2 req", r["request"], 10.0); t("e2 inv", r["investment"], 80.0)
r = A.existing_rule(100.0, 0.0, 0.0, 50.0, 0.0); t("e3 no debt inv", r["investment"], 50.0); t("e3 req 0", r["request"], 0.0)
r = A.existing_rule(0.0, 0.0, 0.0, 0.0, 0.0); t("e4 all zero", r["investment"], 0.0)
r = A.existing_rule(10.0, 10.0, 10.0, 5.0, 5.0); t("e5 op==paid internal 0", r["internal"], 0.0); t("e5 inv 5", r["investment"], 5.0)
r = A.existing_rule(10.0, 5.0, 100.0, 5.0, 0.0); t("e6 internal=5", r["internal"], 5.0); t("e6 inv=5 no credit", r["investment"], 5.0)
r = A.existing_rule(20.0, 5.0, 100.0, 5.0, -3.0); t("e7 neg cap treated 0", r["approved"], 0.0)
r = A.existing_rule(1.0, 4.0, 2.0, 10.0, 100.0); t("e8 partial pay", r["paid"], 2.0); t("e8 deferred", r["deferred"], 2.0); t("e8 internal 0", r["internal"], 0.0); t("e8 approved all", r["approved"], 10.0)
raises("e9 neg op", lambda: A.existing_rule(-1.0, 1.0, 1.0, 1.0, 1.0)); raises("e10 neg due", lambda: A.existing_rule(1.0, -1.0, 1.0, 1.0, 1.0))
# --- single pool (pool=10, due=4: paid 4, internal 6) ---
r = A.single_pool_rule(10.0, 4.0, 8.0, 1.0); t("s1 internal", r["internal"], 6.0); t("s1 req", r["request"], 2.0); t("s1 approved", r["approved"], 1.0); t("s1 inv", r["investment"], 7.0); t("s1 short", r["shortfall"], 1.0)
r = A.single_pool_rule(3.0, 4.0, 8.0, 0.0); t("s2 paid pool", r["paid"], 3.0); t("s2 deferred", r["deferred"], 1.0); t("s2 internal 0", r["internal"], 0.0); t("s2 inv 0", r["investment"], 0.0)
r = A.single_pool_rule(92.444275, 91.538256, 133.56, 0.0010419); t("s3 internal .906019", r["internal"], 92.444275 - 91.538256, 1e-9); t("s3 inv", r["investment"], 0.906019 + 0.0010419, 1e-9)
r = A.single_pool_rule(5.0, 5.0, 0.0, 0.0); t("s4 zero want", r["investment"], 0.0)
# conservation: paid + internal == pool when due>=0
for pool, due in ((10.0, 4.0), (3.0, 4.0), (0.0, 0.0), (7.5, 7.5)):
    r = A.single_pool_rule(pool, due, 1.0, 0.0); t("s5 conserve %s/%s" % (pool, due), r["paid"] + r["internal"], pool)
# pool rule never exceeds existing rule's use of same total? internal_pool >= max(0, op-paid) when pool >= op (hand: pool 20, op 15, due 12 -> pool internal 8, existing 3)
t("s6 pool>=existing", A.single_pool_rule(20.0, 12.0, 100.0, 0.0)["internal"] >= A.existing_rule(15.0, 12.0, 20.0, 100.0, 0.0)["internal"], True)
raises("s7 neg pool", lambda: A.single_pool_rule(-1.0, 1.0, 1.0, 1.0))
# --- ledger: single use ---
L = A.Ledger(); L.add_source("deposit", 10.0); L.add_source("inflow", 5.0); L.spend("deposit", "principal", 7.0); t("l1 remaining", L.remaining("deposit"), 3.0)
raises("l2 duplicate claim", lambda: L.spend("deposit", "principal", 1.0)); raises("l3 overdraw", lambda: L.spend("deposit", "invest", 3.5))
L.spend("deposit", "invest", 3.0); t("l4 exact", L.remaining("deposit"), 0.0); raises("l5 dup source", lambda: L.add_source("deposit", 1.0)); raises("l6 neg source", lambda: L.add_source("x", -1.0))
L2 = A.Ledger(); L2.add_source("unid", None); raises("l7 unidentified source", lambda: L2.spend("unid", "u", 1.0)); t("l8 remaining None", L2.remaining("unid"), None)
raises("l9 neg amount", lambda: L.spend("inflow", "u", -1.0))
# --- identities ---
t("i1 closing deposit", A.closing_deposit_identity(10.0, 7.0, 1.0), 4.0); t("i2", A.funds_with_borrowing(10.0, 2.5), 12.5)
# --- picard: e(x) = -(x-1)(x-2)(x-3), fixed points 1(stable) 2(unstable) 3(stable) ---
def T(x): v = x[0]; return [v - (v - 1) * (v - 2) * (v - 3)]
r = F.picard(T, [0.5], 0.35, 1e-10, 2000); t("p1 seed .5 -> 1", round(r["x"][0], 6), 1.0); t("p1 conv", r["converged"], True)
r = F.picard(T, [2.5], 0.35, 1e-10, 2000); t("p2 seed 2.5 -> 3", round(r["x"][0], 6), 3.0)
r = F.picard(T, [1.9], 0.35, 1e-10, 2000); t("p3 seed 1.9 -> 1", round(r["x"][0], 6), 1.0)
r = F.picard(T, [2.1], 0.35, 1e-10, 2000); t("p4 seed 2.1 -> 3", round(r["x"][0], 6), 3.0)
r = F.picard(T, [2.0], 0.35, 1e-10, 50); t("p5 exact unstable fp stays", r["x"][0], 2.0); t("p5 iters 1", r["iters"], 1)
r = F.picard(T, [3.0], 0.35, 1e-12, 50, seed_scale=0.8); t("p6 seed_scale .8 -> 2.4 -> 3", round(r["x"][0], 6), 3.0)
r = F.picard(T, [3.0], 0.35, 1e-12, 50, seed_scale=0.5); t("p7 seed_scale .5 -> 1.5 -> 1", round(r["x"][0], 6), 1.0)
r = F.picard(T, [0.5], 0.35, 1e-10, 2); t("p8 not converged", r["converged"], False); t("p8 iters", r["iters"], 2)
# damping 0.35 step by hand: x0=0.5, e=1.875 -> x1=0.5+0.65625
r = F.picard(T, [0.5], 0.35, 1e-10, 1); t("p9 first step", r["x"][0], 0.5 + 0.35 * 1.875, 1e-12)
# mutation guard
def Tbad(x): x[0] += 1.0; return list(x)
raises("p10 mutation detected", lambda: F.picard(Tbad, [0.0]), RuntimeError)
raises("p11 dim mismatch", lambda: F.picard(lambda x: [0.0, 0.0], [0.0]))
# --- tail rate / bound ---
t("r1 rate .5", F.tail_rate([8.0, 4.0, 2.0, 1.0, 0.5], 4), 0.5); t("r2 none", F.tail_rate([1.0]), None); t("r3 skip zeros", F.tail_rate([0.0, 0.0]), None)
t("r4 bound", F.distance_bound(1.0, 0.5), 1.0); t("r5 bound none rate>=1", F.distance_bound(1.0, 1.0), None); t("r6 none", F.distance_bound(1.0, None), None)
# --- classify ---
S = {"a": [1.0, 2.0], "b": [1.0, 2.0], "c": [1.0, 2.001], "d": [5.0, 6.0]}
Lb = {"a": (True, True, True), "b": (True, True, True), "c": (True, True, True), "d": (False, False, False)}
c = F.classify_solutions(S, 1e-8, Lb)
t("c1 identical", c[("a", "b")][0], "IDENTICAL"); t("c2 tol separated", c[("a", "c")][0], "SAME_BRANCH_TOL_SEPARATED"); t("c3 distinct", c[("a", "d")][0], "DISTINCT_BRANCH"); t("c4 dist", c[("a", "c")][1], 0.001, 1e-12)
c = F.classify_solutions({"a": [1.0], "c": [1.0 + 1e-9]}, 1e-8, {"a": (True,), "c": (True,)}); t("c5 approx", c[("a", "c")][0], "SAME_BRANCH_APPROX")
# --- flags ---
t("f1", F.active_flags(91.5, 91.538, 0.001, 0.001), (True, True, True)); t("f2", F.active_flags(91.538256, 91.538256, 22.1, 23.2), (False, False, False))
t("f3 none", F.active_flags(None, 1.0, None, None), (None, None, None)); t("f4 eps", F.active_flags(10.0 - 1e-7, 10.0, 5.0, 5.0), (False, False, False))
t("sw1", F.regime_switches([(1,), (1,), (2,), (2,), (1,)]), [2, 4]); t("sw2 none", F.regime_switches([(1,)]), [])
t("inf1", F.infeasible_control(106.36, 0.0, 91.538), True); t("inf2", F.infeasible_control(91.538, 0.0, 91.538), False); t("inf3", F.infeasible_control(-0.1, 0.0, 1.0), True)
print(f"tests {ok}/{n}"); sys.exit(0 if ok == n else 1)
