"""Hand-calculated vectors for NativeRebate (fixed BEFORE any run).  usage: python3 -I -B tests_m23c.py STAGE_DIR [ENGINE_SRC]"""
import sys, os, tempfile, importlib
stage = sys.argv[1]; sys.path.insert(0, stage)
engine_src = sys.argv[2] if len(sys.argv) > 2 else None
ok = bad = 0
def chk(name, cond):
    global ok, bad
    if cond: ok += 1
    else: bad += 1; print("FAIL", name)
def close(a, b, t=1e-12): return abs(a - b) <= t
def env(**kw):
    for k in [k for k in os.environ if k.startswith("SPE_F_REBATE")]: del os.environ[k]
    for k, v in kw.items(): os.environ[k] = v
def raises(f, exc=ValueError):
    try: f()
    except exc: return True
    return False
import NativeRebate as R
importlib.reload(R)

# T1-T2 prescribed pool 4 -> rebate 2 + repayment 2 from 2036 only (start year), one-year lag labelled by source year
env(SPE_F_REBATE="ON", SPE_F_REBATE_BASIS="TEST_POOL", SPE_F_REBATE_TEST_POOL="4")
r = R.Rebate("F")
chk("before start", r.amount(2035, 10.0) == 0.0 and not r.rows)
chk("start 2036 paid 2", close(r.amount(2036, 10.0), 2.0))
row = r.rows[-1]
chk("pool 4 entitled 2 repay 2", row["pool"] == 4.0 and row["rebate_entitled"] == 2.0 and row["repayment_leg"] == 2.0 and row["source_year"] == 2035)
chk("50:50 identity", close(row["rebate_entitled"] + row["repayment_leg"], row["pool"]))
# T3 cash gate: available 1.0 -> paid 1.0, deferred 1.0 ; negative available -> 0
chk("gate partial", close(r.amount(2037, 1.0), 1.0) and close(r.rows[-1]["deferred_for_cash"], 1.0))
chk("gate negative", r.amount(2038, -5.0) == 0.0 and close(r.rows[-1]["deferred_for_cash"], 2.0))
# T4 duplicate distribution for one source year
chk("duplicate source year", raises(lambda: r.ledger.plan("2037", 2038, 4.0, 0.0, 0.0, False, {2: 1, 3: 1, 4: 1})))
# T5 gate OFF verification mode pays entitlement regardless of cash
env(SPE_F_REBATE="ON", SPE_F_REBATE_BASIS="TEST_POOL", SPE_F_REBATE_TEST_POOL="4", SPE_F_REBATE_CASH_GATE="OFF")
r = R.Rebate("F"); chk("gate OFF pays 2", close(r.amount(2036, -9.0), 2.0))
# T6 SQ_CONS: increase = f_cash - ref_cash = 10 - 7 = 3 -> 1.5 ; f<ref -> 0 ; overlap excluded
env(SPE_F_REBATE="ON", SPE_F_REBATE_BASIS="SQ_CONS")
r = R.Rebate("F"); r.record(2035, 10.0, 7.0); r.record(2036, 5.0, 7.0); r.record(2037, 10.0, 7.0, 1.0)
chk("increase 3 -> 1.5", close(r.amount(2036, 99.0), 1.5))
chk("negative increase -> 0", r.amount(2037, 99.0) == 0.0)
chk("overlap excluded 10-7-1=2 -> 1.0", close(r.amount(2038, 99.0), 1.0))
chk("missing source year raises", raises(lambda: r.amount(2040, 9.0)))
r.record(2039, -3.0, 1.0); chk("negative cash clipped", r.src[2039][0] == 0.0)
# T7 non-F policy is inert
r = R.Rebate("SQ"); chk("SQ inert", (not r.active) and r.amount(2036, 9.0) == 0.0 and r.rows == [])
r = R.Rebate("N3"); chk("N3 inert", (not r.active) and r.amount(2040, 9.0) == 0.0)
# T8 adapter
a = R.Adapter(); a.amt[2036] = 1.5
t = a.extra_transfers(2036, None)
chk("adapter txn", len(t) == 1 and (t[0].payer, t[0].payee, t[0].amount) == ("GOV", "HH", 1.5) and a.rebate_total(2036) == 1.5)
chk("adapter zero -> none", a.extra_transfers(2037, None) == [] and a.rebate_total(2037) == 0.0)
# T9 TAX4_REF reads only the four tax sources
import pandas as pd
with tempfile.TemporaryDirectory() as tmp:
    p = os.path.join(tmp, "ref.csv")
    pd.DataFrame([dict(year=2035, source=s, cash=c) for s, c in
                  [("consumption_tax", 10.0), ("corporate_tax", 5.0), ("income_tax", 20.0), ("other_production_tax", 3.0), ("household_contribution", 99.0)]]).to_csv(p, index=False)
    env(SPE_F_REBATE="ON", SPE_F_REBATE_BASIS="TAX4_REF", SPE_F_REBATE_REF_CSV=p)
    r = R.Rebate("F"); chk("ref sum 38 (contributions excluded)", close(r.ref[2035], 38.0))
    r.record(2035, 44.0, r.ref[2035]); chk("tax4 pool 6 -> 3", close(r.amount(2036, 99.0), 3.0))
# T10 invalid configuration is rejected
env(SPE_F_REBATE="ON"); chk("basis required", raises(lambda: R.Rebate("F")))
env(SPE_F_REBATE="ON", SPE_F_REBATE_BASIS="X"); chk("basis invalid", raises(lambda: R.Rebate("F")))
env(SPE_F_REBATE="YES", SPE_F_REBATE_BASIS="SQ_CONS"); chk("flag invalid", raises(lambda: R.Rebate("F")))
env(SPE_F_REBATE="ON", SPE_F_REBATE_BASIS="SQ_CONS", SPE_F_REBATE_START="2030"); chk("start fixed 2036", raises(lambda: R.Rebate("F")))
env(SPE_F_REBATE="ON", SPE_F_REBATE_BASIS="SQ_CONS", SPE_F_REBATE_CASH_GATE="MAYBE"); chk("gate invalid", raises(lambda: R.Rebate("F")))
env(SPE_F_REBATE="ON", SPE_F_REBATE_BASIS="TEST_POOL"); chk("test pool needs value", raises(lambda: R.Rebate("F")))
env(SPE_F_REBATE="ON", SPE_F_REBATE_BASIS="TEST_POOL", SPE_F_REBATE_TEST_POOL="-1"); chk("test pool non-negative", raises(lambda: R.Rebate("F")))
# T11 flag unset -> disabled
env(); chk("disabled by default", not R.enabled())
# T12 engine anchor for the exact patch exists exactly once in the pinned engine source
if engine_src:
    s = open(engine_src).read(); chk("engine anchor unique", s.count('gov_ext = float(gg["primary_expenditure"]) - ben') == 1)
print(f"tests_m23c {ok}/{ok+bad}")
sys.exit(1 if bad else 0)
