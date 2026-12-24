"""Hand-derived tests for candidate B (expected values fixed before the first run).
Run with the overlay's expbank.py and the unchanged stage file credit_choice.py (Code/ref)."""
import os, sys
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "native_overlay")); sys.path.insert(0, os.path.join(here, "ref"))
import expbank as e
import credit_choice as c

n = fails = 0
def ck(name, got, want, tol=1e-12):
    global n, fails
    n += 1
    ok = abs(got - want) <= tol if isinstance(want, float) else got == want
    if not ok:
        fails += 1; print("FAIL", name, got, want)
def raises(f):
    try: f(); return False
    except ValueError: return True

os.environ.pop("SPE_BANK_RISK", None); os.environ.pop("SPE_BANK_RISK_PD", None)
ck("m1", e.risk_mode(), "OFF"); ck("m2", e.pd_mode(), "ARREARS")
os.environ["SPE_BANK_RISK"] = "BOOKED"; ck("m3", e.risk_mode(), "BOOKED")
os.environ["SPE_BANK_RISK"] = "X"; ck("m4", raises(e.risk_mode), True); os.environ.pop("SPE_BANK_RISK")
os.environ["SPE_BANK_RISK_PD"] = "Z"; ck("m5", raises(e.pd_mode), True); os.environ.pop("SPE_BANK_RISK_PD")
# constants
ck("k1", e.RATE_NFC, 0.0061); ck("k2", e.RATE_DEP, 0.0056); ck("k3", e.PD_FLOOR, 0.001); ck("k4", e.PD_LO, 0.02)

# nfc_pd: share of incremental credit in arrears at the previous year-end, floored at 0.001, capped at 1
ck("p1", e.nfc_pd(30., 120.), 0.25)
ck("p2", e.nfc_pd(0., 120.), 0.001)
ck("p3", e.nfc_pd(0.06, 120.), 0.001)          # share 0.0005 < floor
ck("p4", e.nfc_pd(5., 0.), 0.001)              # no incremental credit -> floor
ck("p5", e.nfc_pd(None, None), 0.001)
ck("p6", e.nfc_pd(200., 100.), 1.0)
ck("p7", e.nfc_pd(-3., 100.), 0.001)
os.environ["SPE_BANK_RISK_PD"] = "FLOOR"; ck("p8", e.nfc_pd(30., 120.), 0.001); os.environ.pop("SPE_BANK_RISK_PD")
# expected returns through the unchanged evaluate(): horizon 5, LGD 0.5 (existing scenarios), liq/cap irrelevant to profit
def loan(pd):
    return c.candidate("NFC", "DOMESTIC_LOAN_NFC", 100., coupon_rate=e.RATE_NFC, coupon_basis=True, maturity_years=5.,
                       scenarios=[dict(p=1 - pd, recovered=1., written_off=0.), dict(p=pd, recovered=0., written_off=.5)],
                       funding_rate=e.RATE_DEP, liquidity_use=.2, capital_use=.0371)
bond = c.candidate("GOV", "GOV_BOND_BUY", 100., coupon_rate=.00698, coupon_basis=True, funding_rate=e.RATE_DEP, liquidity_use=.2, capital_use=.0371)
ev = lambda x: c.evaluate(x)["profit_annual"]
ck("r1", ev(bond), 0.00698 - 0.0056, 1e-12)                       # 0.00138
ck("r2", ev(loan(0.001)), 0.0061 - 0.0056 - 0.001 * 0.5 / 5, 1e-12)  # 0.0004
ck("r3", ev(loan(0.005)), 0.0, 1e-12)                              # break-even default probability 0.005
ck("r4", ev(loan(0.25)), 0.0005 - 0.25 * 0.1, 1e-12)               # -0.0245 -> declined by the hurdle
ck("r5", ev(bond) > ev(loan(0.001)), True)                         # bond ranks above even the least risky loan
ck("r6", ev(loan(0.001)) > 0, True)
# monotone response: higher default probability never raises the expected return
prev = 1e9; mono = True
for k in range(0, 41):
    v = ev(loan(0.001 + 0.0125 * k * 0.0 + 0.025 * k / 40)); mono &= v <= prev + 1e-15; prev = v
ck("r7", mono, True)
# higher booked loan rate raises it, higher funding cost lowers it (partial effects)
hi = c.candidate("NFC", "DOMESTIC_LOAN_NFC", 100., coupon_rate=.0071, coupon_basis=True, maturity_years=5.,
                 scenarios=[dict(p=.999, recovered=1., written_off=0.), dict(p=.001, recovered=0., written_off=.5)], funding_rate=e.RATE_DEP, liquidity_use=.2, capital_use=.0371)
ck("r8", ev(hi) - ev(loan(0.001)), 0.001, 1e-12)
# break-even identity: pd* = (rate - funding)/(0.5/5)
ck("r9", (e.RATE_NFC - e.RATE_DEP) / (0.5 / 5), 0.005, 1e-12)
# ties: equal expected return and per-liquidity score -> id order (existing rank_key)
ck("t1", c.rank_key(0.01, 0., 5., "A") < c.rank_key(0.01, 0., 5., "B"), True)
# zero request -> zero amount candidate, evaluate does not fail
z = c.candidate("NFC", "DOMESTIC_LOAN_NFC", 0., coupon_rate=e.RATE_NFC, coupon_basis=True, maturity_years=5., scenarios=None, funding_rate=e.RATE_DEP, liquidity_use=.2, capital_use=.0371)
ck("z1", c.evaluate(z)["status"], "UNKNOWN_RECOVERY")
print(f"tests_br {n - fails}/{n}")
sys.exit(1 if fails else 0)
