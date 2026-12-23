"""Hand vectors fixed BEFORE first run. usage: python3 -I -B tests.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import expect as E, fundalloc as A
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
    except Exception as e: print("FAIL wrong exc", name, repr(e)); return
    print("FAIL no raise", name)
# InfoSet: future-information barrier
I = E.InfoSet(); I.put("open_dep", 10.0, "OPENING"); I.put("exp_gdp", 495.0, "EXPECT"); I.put("real_op", 57.0, "SETTLE"); I.put("unk", None, "EXPECT")
t("i1 open at expect", I.read("open_dep", "EXPECT"), 10.0); t("i2 same stage", I.read("exp_gdp", "EXPECT"), 495.0); t("i3 later read ok", I.read("exp_gdp", "CLOSE"), 495.0)
raises("i4 future blocked", lambda: I.read("real_op", "SCREEN"), E.FutureInformation); raises("i5 future blocked expect", lambda: I.read("real_op", "EXPECT"), E.FutureInformation)
t("i6 settle reads settle", I.read("real_op", "SETTLE"), 57.0); t("i7 none kept", I.read("unk", "EXPECT"), None)
raises("i8 dup", lambda: I.put("open_dep", 1.0, "OPENING")); raises("i9 bad stage", lambda: I.put("z", 1.0, "NOON")); raises("i10 bad read stage", lambda: I.read("open_dep", "NOON")); raises("i11 unknown var", lambda: I.read("nope", "CLOSE"), KeyError)
# gdp_expectation / scaling
t("g1", E.gdp_expectation(500.0, -0.01), 495.0); t("g2 none", E.gdp_expectation(None, -0.01), None); t("g3 none", E.gdp_expectation(500.0, None), None); t("g4 zero growth", E.gdp_expectation(500.0, 0.0), 500.0)
t("g5 existing proxy", E.gdp_expectation(508.20040, -0.010952), 508.20040 * (1 - 0.010952), 1e-9)
t("s1", E.scale_by_expectation(100.0, 495.0, 500.0), 99.0); t("s2 none prev", E.scale_by_expectation(None, 495.0, 500.0), None); t("s3 none exp", E.scale_by_expectation(100.0, None, 500.0), None)
raises("s4 zero prev output", lambda: E.scale_by_expectation(100.0, 495.0, 0.0)); raises("s5 neg prev output", lambda: E.scale_by_expectation(100.0, 495.0, -1.0))
# liq_min decomposition
t("l1", E.liq_min_from_cells(459.7433, 1746.8209, 0.5), 0.13159428651214328, 1e-15); t("l2 factor 1", E.liq_min_from_cells(100.0, 400.0, 1.0), 0.25); t("l3 factor 0", E.liq_min_from_cells(100.0, 400.0, 0.0), 0.0)
raises("l4 zero deposits", lambda: E.liq_min_from_cells(1.0, 0.0, 0.5))
t("l5 plus leak", E.liq_min_from_cells(459.7433, 1746.8209, 0.5) + 0.05, 0.18159428651214327, 1e-15)
# carry leftover
t("c1", E.carry_leftover(10.0, 20.0, 0.25), 5.0); t("c2 exhausted", E.carry_leftover(5.0, 20.0, 0.25), 0.0); t("c3 none", E.carry_leftover(None, 20.0, 0.25), None); t("c4 deficit", E.carry_leftover(1.0, 20.0, 0.25), -4.0)
# ordered settlement (funds 100, due 70, orders 60)
r = E.ordered_settlement(100.0, 70.0, 60.0, "PRINCIPAL_FIRST"); t("o1 p", r["principal_paid"], 70.0); t("o1 o", r["orders_paid"], 30.0); t("o1 can", r["orders_cancelled"], 30.0); t("o1 ov", r["principal_overdue"], 0.0); t("o1 left", r["leftover"], 0.0)
r = E.ordered_settlement(100.0, 70.0, 60.0, "ORDERS_FIRST"); t("o2 p", r["principal_paid"], 40.0); t("o2 o", r["orders_paid"], 60.0); t("o2 ov", r["principal_overdue"], 30.0); t("o2 can", r["orders_cancelled"], 0.0)
r = E.ordered_settlement(100.0, 70.0, 60.0, "PRO_RATA"); t("o3 p", r["principal_paid"], 100.0 * 70.0 / 130.0); t("o3 o", r["orders_paid"], 100.0 * 60.0 / 130.0); t("o3 left", r["leftover"], 0.0, 1e-12)
r = E.ordered_settlement(200.0, 70.0, 60.0, "PRO_RATA"); t("o4 full p", r["principal_paid"], 70.0); t("o4 full o", r["orders_paid"], 60.0); t("o4 left", r["leftover"], 70.0)
r = E.ordered_settlement(0.0, 70.0, 60.0, "PRINCIPAL_FIRST"); t("o5 zero funds p", r["principal_paid"], 0.0); t("o5 ov", r["principal_overdue"], 70.0); t("o5 can", r["orders_cancelled"], 60.0)
r = E.ordered_settlement(50.0, 0.0, 60.0, "ORDERS_FIRST"); t("o6 no debt", r["orders_paid"], 50.0); t("o6 can", r["orders_cancelled"], 10.0)
r = E.ordered_settlement(50.0, 60.0, 0.0, "PRINCIPAL_FIRST"); t("o7 no orders", r["principal_paid"], 50.0); t("o7 ov", r["principal_overdue"], 10.0)
for order in ("PRINCIPAL_FIRST", "ORDERS_FIRST", "PRO_RATA"):
    for f in (0.0, 30.0, 100.0, 130.0, 250.0):
        r = E.ordered_settlement(f, 70.0, 60.0, order); t(f"cons {order} {f}", r["principal_paid"] + r["orders_paid"] + r["leftover"], f, 1e-12)
        t(f"cap {order} {f}", r["principal_paid"] <= 70.0 + 1e-12 and r["orders_paid"] <= 60.0 + 1e-12, True)
raises("o8 bad order", lambda: E.ordered_settlement(1.0, 1.0, 1.0, "RANDOM")); raises("o9 neg funds", lambda: E.ordered_settlement(-1.0, 1.0, 1.0, "PRO_RATA")); raises("o10 none", lambda: E.ordered_settlement(None, 1.0, 1.0, "PRO_RATA"))
b = E.ordering_bounds(100.0, 70.0, 60.0); t("b1 pmin", b["principal_paid_min"], 40.0); t("b1 pmax", b["principal_paid_max"], 70.0); t("b1 omin", b["orders_paid_min"], 30.0); t("b1 omax", b["orders_paid_max"], 60.0)
b = E.ordering_bounds(200.0, 70.0, 60.0); t("b2 no conflict pmin=pmax", b["principal_paid_min"] == b["principal_paid_max"], True)
# jacobian: T(x+s e_j)-T(x) for linear map [[.5,1],[2,-.3]] with shifts .01
d = {0: [0.005, 0.02], 1: [0.01, -0.003]}; sh = {0: 0.01, 1: 0.01}; J = E.jacobian_columns(d, sh, [0, 1])
t("j1 00", J[0][0], 0.5); t("j2 01", J[0][1], 1.0); t("j3 10", J[1][0], 2.0); t("j4 11", J[1][1], -0.3)
d2 = {0: [-0.005, -0.02], 1: [-0.01, 0.003]}; J2 = E.jacobian_columns(d2, {0: -0.01, 1: -0.01}, [0, 1]); t("j5 negative shift same slopes", J2[0][1], 1.0)
raises("j6 zero shift", lambda: E.jacobian_columns(d, {0: 0.0, 1: 0.01}, [0, 1]))
M = E.iteration_matrix([[0.5, 1.0], [2.0, -0.3]], 0.35); t("m1 00", M[0][0], 0.65 + 0.35 * 0.5); t("m2 01", M[0][1], 0.35); t("m3 11", M[1][1], 0.65 - 0.35 * 0.3)
t("sr1 identity-like", E.spectral_radius([[0.5, 0.0], [0.0, 0.2]]), 0.5); t("sr2 diag neg", E.spectral_radius([[-0.9, 0.0], [0.0, 0.2]]), 0.9); t("sr3 rotation", E.spectral_radius([[0.0, -2.0], [2.0, 0.0]]), 2.0, 1e-9)
t("sr4 damped zero map", E.spectral_radius(E.iteration_matrix([[0.0]], 0.35)), 0.65)
# reused ledger
L = A.Ledger(); L.add_source("dep", 10.0); L.spend("dep", "principal", 6.0); raises("l1 dup", lambda: L.spend("dep", "principal", 1.0)); raises("l2 overdraw", lambda: L.spend("dep", "orders", 5.0)); L.spend("dep", "orders", 4.0); t("l3 empty", L.remaining("dep"), 0.0)
print(f"tests {ok}/{n}"); sys.exit(0 if ok == n else 1)
