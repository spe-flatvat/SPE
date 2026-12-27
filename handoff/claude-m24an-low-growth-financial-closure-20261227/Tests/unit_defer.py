"""M24am unit test: SPE_F_ALLOC=DEFER ledger with a prescribed cash path (mechanism only, not policy values).
usage: python -I -B unit_defer.py <stages/bank_cb directory>"""
import os, sys, math, random
sys.path.insert(0, sys.argv[1])
for k in list(os.environ):
    if k.startswith("SPE_F_"): del os.environ[k]
os.environ.update(SPE_F_REBATE="ON", SPE_F_REBATE_BASIS="TEST_POOL", SPE_F_REBATE_TEST_POOL="10",
                  SPE_F_REBATE_TEST_ANY_POLICY="ON", SPE_F_ALLOC="DEFER", SPE_F_ALLOC_SUSPEND="BACKLOG_OPEN")
import NativeRebate

def check(reb):
    executed = {}
    for r in reb.defer_rows:
        e = executed.setdefault(r["source_year"], [0.0, 0.0])
        e[0] += r["executed_repayment"]; e[1] += r["executed_rebate"]
    for y, e in reb.defer.items():
        x = executed.get(y, [0.0, 0.0])
        assert abs(e["planned_repay"] - x[0] - e["repay"]) < 1e-8, ("repay conservation", y)
        assert abs(e["planned_rebate"] - x[1] - e["rebate"]) < 1e-8, ("rebate conservation", y)
        assert e["repay"] >= -1e-12 and e["rebate"] >= -1e-12

def run(order, path):
    if order: os.environ["SPE_F_ALLOC_ORDER"] = order
    else: os.environ.pop("SPE_F_ALLOC_ORDER", None)
    reb = NativeRebate.Rebate("F")
    start = reb.start
    out = []
    for i, (cash, mat, susp) in enumerate(path):
        y = start + i
        booked = reb.amount_formal(y, cash, mat, susp)
        assert booked + reb.repay_due <= cash + 1e-9, "cash used twice"
        assert reb.repay_due <= mat + 1e-9, "repayment above maturity"
        out.append((booked, reb.repay_due, reb.rows[-1]["deferred_balance"]))
        check(reb)
    return reb, out

# 1) no cash for 3 years, then ample cash: everything deferred, then executed exactly once
reb, out = run("", [(0, 100, False)] * 3 + [(1000, 1000, False), (1000, 1000, False)])
P = reb.defer[reb.start - 1]["planned_rebate"] + reb.defer[reb.start - 1]["planned_repay"]
assert P > 0
assert all(b == 0 and r == 0 for b, r, _ in out[:3]) and abs(out[2][2] - 3 * P) < 1e-8
assert abs(sum(out[3][:2]) - 4 * P) < 1e-8 and out[3][2] < 1e-8 and abs(sum(out[4][:2]) - P) < 1e-8
print("T1 defer then execute once: PASS", "per-year allocation", P)
# 2) partial cash: current year first by default, backlog first with the sensitivity switch
half = P / 2
reb, out = run("", [(0, 100, False), (half, 100, False)])
assert reb.defer[reb.start - 1]["repay"] + reb.defer[reb.start - 1]["rebate"] == P
reb, out = run("BACKLOG_FIRST", [(0, 100, False), (half, 100, False)])
assert abs(reb.defer[reb.start - 1]["repay"] + reb.defer[reb.start - 1]["rebate"] - half) < 1e-8
print("T2 execution order switch: PASS")
# 3) suspension: nothing executed while suspended; on resumption at most one suspended source year per year
reb, out = run("", [(1000, 1000, True)] * 3 + [(1000, 1000, False)] * 4)
assert all(b == 0 and r == 0 for b, r, _ in out[:3])
assert [round(sum(x[:2]) / P, 6) for x in out[3:]] == [2.0, 2.0, 2.0, 1.0] and out[-1][2] < 1e-8
print("T3 suspension pace and no duplication: PASS")
# 4) random paths
rng = random.Random(1)
for order in ("", "BACKLOG_FIRST"):
    for _ in range(300):
        run(order, [(rng.choice([0, rng.random() * 3 * P]), rng.random() * P, rng.random() < 0.2) for _ in range(20)])
print("T4 600 random paths (conservation, one-time execution, cash and maturity limits): PASS")
