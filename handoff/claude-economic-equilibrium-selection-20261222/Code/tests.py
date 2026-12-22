"""Hand vectors fixed BEFORE first run. usage: python3 -I -B tests.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timing as T, fundalloc as A, fixedpoint as F
n = ok = 0
def t(name, got, exp, tol=1e-12):
    global n, ok; n += 1
    if exp is None or isinstance(exp, (bool, str, list, dict, tuple)): good = got == exp
    else: good = got is not None and abs(got - exp) <= tol
    if good: ok += 1
    else: print("FAIL", name, got, exp)
def raises(name, fn, exc=ValueError):
    global n, ok; n += 1
    try: fn()
    except exc: ok += 1; return
    except Exception as e: print("FAIL wrong exc", name, e); return
    print("FAIL no raise", name)
# free liquidity / cap: R=20,D=100,m=.1 -> 10 ; cap cost .2 -> 50
t("f1", T.free_liquidity(20.0, 100.0, 0.1), 10.0); t("f2 neg", T.free_liquidity(5.0, 100.0, 0.1), -5.0); t("f3 none", T.free_liquidity(None, 1.0), None); t("f4 none", T.free_liquidity(1.0, None), None)
t("c1", T.credit_cap_from_free(10.0, 0.2), 50.0); t("c2 neg->0", T.credit_cap_from_free(-5.0, 0.2), 0.0); t("c3 none", T.credit_cap_from_free(None), None); t("c4 zero", T.credit_cap_from_free(0.0, 0.2), 0.0)
t("c5 defaults", T.credit_cap_from_free(0.18159428651214327), 1.0, 1e-12); t("c6 liq_min+leak", T.LIQ_COST - T.LIQ_MIN, 0.05, 1e-15)
# screen dependence: open R=20,D=100 -> 10 ; screen R=18,D=90 -> 9 ; flow=-1
s = T.screen_dependence(20.0, 100.0, 18.0, 90.0, 0.1); t("s1 open", s["free_open"], 10.0); t("s2 screen", s["free_screen"], 9.0); t("s3 flow", s["flow_part"], -1.0)
s = T.screen_dependence(20.0, 100.0, None, 90.0, 0.1); t("s4 none", s["flow_part"], None); t("s5 open kept", s["free_open"], 10.0)
s = T.screen_dependence(10.0, 100.0, 10.0, 100.0, 0.1); t("s6 zero flow", s["flow_part"], 0.0)
# plan_and_realise hand case 1: open=10,E=40,real=30,due=30,wanted=50,cap=5
r = T.plan_and_realise(10.0, 40.0, 30.0, 30.0, 50.0, 5.0)
t("p1 fe", r["funds_expected"], 50.0); t("p1 pp", r["principal_plan"], 30.0); t("p1 ip", r["internal_plan"], 20.0); t("p1 req", r["request"], 30.0); t("p1 c", r["credit"], 5.0); t("p1 iplan", r["investment_plan"], 25.0)
t("p1 fr", r["funds_real"], 40.0); t("p1 pr", r["principal_real"], 30.0); t("p1 arrears", r["arrears"], 0.0); t("p1 ireal", r["investment_real"], 15.0); t("p1 cu", r["credit_used"], 5.0); t("p1 unf", r["unfunded_orders"], 10.0); t("p1 err", r["expectation_error"], -10.0); t("p1 close", r["closing_deposit"], 0.0)
# case 2: realised == expected -> plan fully realised: open=10,E=40,real=40,due=30,wanted=50,cap=5
r = T.plan_and_realise(10.0, 40.0, 40.0, 30.0, 50.0, 5.0); t("p2 ireal=iplan", r["investment_real"], 25.0); t("p2 err 0", r["expectation_error"], 0.0); t("p2 unf 0", r["unfunded_orders"], 0.0); t("p2 cu", r["credit_used"], 5.0); t("p2 close", r["closing_deposit"], 0.0)
# case 3: realised exceeds expected: real=60 -> fr=70, pr=30, avail 40, ireal=min(25,45)=25, cu=max(0,25-40)=0 -> closing=70-30-25=15
r = T.plan_and_realise(10.0, 40.0, 60.0, 30.0, 50.0, 5.0); t("p3 ireal", r["investment_real"], 25.0); t("p3 cu 0", r["credit_used"], 0.0); t("p3 close", r["closing_deposit"], 15.0); t("p3 err", r["expectation_error"], 20.0)
# case 4: funds short of due: open=5,E=20,real=10,due=50,wanted=30,cap=100: fe=25,pp=25,ip=0,req=30,c=30,iplan=30; fr=15,pr=15,arrears=35,avail=0,ireal=min(30,30)=30,cu=30
r = T.plan_and_realise(5.0, 20.0, 10.0, 50.0, 30.0, 100.0); t("p4 pp", r["principal_plan"], 25.0); t("p4 iplan", r["investment_plan"], 30.0); t("p4 pr", r["principal_real"], 15.0); t("p4 arrears", r["arrears"], 35.0); t("p4 ireal", r["investment_real"], 30.0); t("p4 cu", r["credit_used"], 30.0); t("p4 close", r["closing_deposit"], 0.0)
# case 5: zero credit cap: open=0,E=100,real=100,due=40,wanted=100,cap=0: fe=100,pp=40,ip=60,req=40,c=0,iplan=60; fr=100,pr=40,avail=60,ireal=60,cu=0,unf=0
r = T.plan_and_realise(0.0, 100.0, 100.0, 40.0, 100.0, 0.0); t("p5 c 0", r["credit"], 0.0); t("p5 iplan", r["investment_plan"], 60.0); t("p5 ireal", r["investment_real"], 60.0); t("p5 close", r["closing_deposit"], 0.0)
# case 6: no debt: due=0,wanted=30,E=50,open=0,cap=0 -> iplan=30, real=50 -> ireal 30, close 20
r = T.plan_and_realise(0.0, 50.0, 50.0, 0.0, 30.0, 0.0); t("p6 iplan", r["investment_plan"], 30.0); t("p6 close", r["closing_deposit"], 20.0); t("p6 pp", r["principal_plan"], 0.0)
# case 7: plan only (realised None)
r = T.plan_and_realise(10.0, 40.0, None, 30.0, 50.0, 5.0); t("p7 plan ok", r["investment_plan"], 25.0); t("p7 fr none", r["funds_real"], None); t("p7 close none", r["closing_deposit"], None); t("p7 err none", r["expectation_error"], None)
# case 8: negative cap treated as zero
r = T.plan_and_realise(10.0, 40.0, 40.0, 30.0, 50.0, -3.0); t("p8 c 0", r["credit"], 0.0); t("p8 iplan", r["investment_plan"], 20.0)
# conservation: for p1..p6 principal_real + internal spent + closing == funds_real
for args in ((10.0, 40.0, 30.0, 30.0, 50.0, 5.0), (10.0, 40.0, 60.0, 30.0, 50.0, 5.0), (5.0, 20.0, 10.0, 50.0, 30.0, 100.0), (0.0, 50.0, 50.0, 0.0, 30.0, 0.0)):
    r = T.plan_and_realise(*args); t("cons %s" % (args,), r["principal_real"] + (r["investment_real"] - r["credit_used"]) + r["closing_deposit"], r["funds_real"])
# errors
raises("e1 none cap", lambda: T.plan_and_realise(1.0, 1.0, 1.0, 1.0, 1.0, None)); raises("e2 none expected", lambda: T.plan_and_realise(1.0, None, 1.0, 1.0, 1.0, 1.0)); raises("e3 neg due", lambda: T.plan_and_realise(1.0, 1.0, 1.0, -1.0, 1.0, 1.0))
raises("e4 neg real", lambda: T.plan_and_realise(1.0, 1.0, -1.0, 1.0, 1.0, 1.0)); raises("e5 neg open", lambda: T.plan_and_realise(-1.0, 1.0, 1.0, 1.0, 1.0, 1.0)); raises("e6 none due", lambda: T.plan_and_realise(1.0, 1.0, 1.0, None, 1.0, 1.0))
# pair slope
t("sl1", T.pair_slope(5.5, -5.0), -5.0 / 5.5); t("sl2 zero dP", T.pair_slope(0.0, 3.0), None); t("sl3 none", T.pair_slope(None, 1.0), None); t("sl4", T.pair_slope(-2.0, 4.0), -2.0)
# seed groups
t("g1", T.seed_branch_groups([(1.0, "A"), (1.1, "A"), (0.8, "B"), (0.9, "C"), (1.0, "A")]), {"A": [1.0, 1.1], "B": [0.8], "C": [0.9]}); t("g2 empty", T.seed_branch_groups([]), {})
# spread / rank
t("sp1", T.branch_spread([1.0, 4.0, None, 2.0]), 3.0); t("sp2 one", T.branch_spread([1.0, None]), None); t("sp3 empty", T.branch_spread([]), None)
t("rk1", T.rank_of(5.0, [3.0, 7.0, 9.0]), 3); t("rk2 top", T.rank_of(10.0, [3.0, 7.0]), 1); t("rk3 tie not above", T.rank_of(5.0, [5.0, 4.0]), 1); t("rk4 last", T.rank_of(0.0, [1.0, 2.0]), 3)
# reused ledger: duplicate use rejected, overdraw rejected
L = A.Ledger(); L.add_source("dep", 10.0); L.spend("dep", "principal", 6.0); raises("l1 dup", lambda: L.spend("dep", "principal", 1.0)); raises("l2 overdraw", lambda: L.spend("dep", "invest", 5.0)); L.spend("dep", "invest", 4.0); t("l3 remaining", L.remaining("dep"), 0.0)
# reused picard: mutation detected
def Tbad(x): x[0] += 1.0; return list(x)
raises("m1 mutation", lambda: F.picard(Tbad, [0.0]), RuntimeError)
# existing rule regression (hand: op=56,due=91,funds=92,wanted=133,cap=.5 -> inv .5)
t("x1 existing", A.existing_rule(56.0, 91.0, 92.0, 133.0, 0.5)["investment"], 0.5)
print(f"tests {ok}/{n}"); sys.exit(0 if ok == n else 1)
