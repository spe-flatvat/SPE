"""Hand vectors for the verification-only any-policy transfer.  usage: python3 -I -B tests_m23d.py STAGE_DIR"""
import sys, os
sys.path.insert(0, sys.argv[1]); ok = bad = 0
def chk(n, c):
    global ok, bad
    if c: ok += 1
    else: bad += 1; print("FAIL", n)
def env(**kw):
    for k in [k for k in os.environ if k.startswith("SPE_F_REBATE")]: del os.environ[k]
    os.environ.update(kw)
def raises(f):
    try: f()
    except ValueError: return True
    return False
import NativeRebate as R
env(SPE_F_REBATE="ON", SPE_F_REBATE_BASIS="TEST_POOL", SPE_F_REBATE_TEST_POOL="4", SPE_F_REBATE_CASH_GATE="OFF", SPE_F_REBATE_TEST_ANY_POLICY="ON")
for pol in ("SQ", "F", "N3"):
    r = R.Rebate(pol); chk(pol + " active", r.active); chk(pol + " 2035 none", r.amount(2035) == 0.0); chk(pol + " 2036 = 2.0", abs(r.amount(2036) - 2.0) < 1e-12)
env(SPE_F_REBATE="ON", SPE_F_REBATE_BASIS="SQ_CONS", SPE_F_REBATE_TEST_ANY_POLICY="ON"); chk("any-policy needs TEST_POOL", raises(lambda: R.Rebate("SQ")))
env(SPE_F_REBATE="ON", SPE_F_REBATE_BASIS="TEST_POOL", SPE_F_REBATE_TEST_POOL="4"); chk("SQ inert without the any-policy flag", not R.Rebate("SQ").active)
print(f"tests_m23d {ok}/{ok+bad}"); sys.exit(1 if bad else 0)
