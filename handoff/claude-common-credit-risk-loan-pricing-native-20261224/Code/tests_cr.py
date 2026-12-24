"""Hand-derived tests for candidate CR (expected values fixed before the first run)."""
import os, sys
from fractions import Fraction as F
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "native_overlay")); sys.path.insert(0, os.path.join(here, "ref"))
import expbank as e
import credit_choice as c
n = fails = 0
def ck(name, got, want, tol=1e-12):
    global n, fails
    n += 1
    ok = abs(got - want) <= tol if isinstance(want, float) else got == want
    if not ok: fails += 1; print("FAIL", name, got, want)
def raises(f):
    try: f(); return False
    except ValueError: return True
def reset():
    e.HIST.clear(); e.QUOTE.clear(); e.OPEN_COHORTS[:] = []
for k in ("SPE_CR_RISK", "SPE_CR_PRICE", "SPE_CR_HURDLE", "SPE_BANK_RISK"): os.environ.pop(k, None)
# constants
ck("k1", e.EL_FLOOR, 0.0001); ck("k2", e.MARGIN, 0.0004); ck("k3", e.LGD, 0.5); ck("k4", e.HORIZON, 5.0)
# flags
ck("f0", e.cr_flags(), (False, False, False))
os.environ["SPE_CR_RISK"] = "ON"; ck("f1", e.cr_flags(), (True, False, False))
os.environ["SPE_CR_PRICE"] = "ON"; ck("f2", e.cr_flags(), (True, True, False))
os.environ["SPE_CR_HURDLE"] = "ON"; ck("f3", e.cr_flags(), (True, True, True))
os.environ["SPE_BANK_RISK"] = "BOOKED"; ck("f4", raises(e.cr_flags), True); os.environ.pop("SPE_BANK_RISK")
os.environ.pop("SPE_CR_RISK"); ck("f5", raises(e.cr_flags), True)
os.environ["SPE_CR_RISK"] = "ON"; os.environ.pop("SPE_CR_PRICE"); ck("f6", raises(e.cr_flags), True)   # hurdle without price
os.environ["SPE_CR_HURDLE"] = "X"; ck("f7", raises(e.cr_flags), True)
for k in ("SPE_CR_RISK", "SPE_CR_PRICE", "SPE_CR_HURDLE"): os.environ.pop(k, None)
# empty history: nothing observed -> floor, booked quote
reset(); r = e.cr_estimate(2030)
ck("e1", r["hazard"], None); ck("e2", r["p_cum"], 0.001); ck("e3", r["el_annual"], 0.0001); ck("e4", r["status"], "NO_ARREARS_OBSERVED")
ck("e5", e.cr_quote(r, True), 0.0061); ck("e6", e.cr_quote(r, False), 0.0061)
# history: exposure 10,20,40 then arrears 10 on principal 80
reset()
for y, a, i in ((2030, 0., 10.), (2031, 0., 20.), (2032, 0., 40.), (2033, 10., 80.)): e.HIST[y] = dict(A=a, inc=i)
r = e.cr_estimate(2034)
ck("h1", r["new_cum"], 10.); ck("h2", r["cured_cum"], 0.); ck("h3", r["exposure_years"], 70.)       # 0+10+20+40
ck("h4", r["hazard"], 10 / 70, 1e-15)
want_p = float(1 - F(6, 7) ** 5)
ck("h5", r["p_cum"], want_p, 1e-15); ck("h6", r["loss_given"], 0.5); ck("h7", r["status"], "CURE_NOT_YET_OBSERVED")
ck("h8", r["el_annual"], 0.5 * want_p / 5, 1e-15)                  # per-year loss = LGD x cumulative probability / 5, not LGD x hazard
ck("h9", r["el_annual"] > 0.5 * (10 / 70), False)                  # annual != flow rate: the period units differ
q = e.cr_quote(r, True); ck("q1", q, 0.0056 + 0.5 * want_p / 5 + 0.0004, 1e-15); ck("q2", e.cr_quote(r, False), 0.0061)
# the estimate at 2033 cannot see 2033 (no look-ahead); 2032 sees none of the arrears
ck("n1", e.cr_estimate(2033)["new_cum"], 0.); ck("n2", e.cr_estimate(2034)["new_cum"], 10.)
# bank return through the unchanged evaluate(): at the quote the net return equals the required margin, at the booked rate it is negative
def loan(rate, est):
    return c.candidate("NFC", "DOMESTIC_LOAN_NFC", 100., coupon_rate=rate, coupon_basis=True, maturity_years=5.,
        scenarios=[dict(p=1 - est["p_cum"], recovered=1., written_off=0.), dict(p=est["p_cum"], recovered=0., written_off=est["loss_given"])],
        funding_rate=e.RATE_DEP, liquidity_use=.2, capital_use=.0371)
ev = lambda x: c.evaluate(x)["profit_annual"]
ck("b1", ev(loan(q, r)), 0.0004, 1e-12)
ck("b2", ev(loan(0.0061, r)), 0.0061 - 0.0056 - 0.5 * want_p / 5, 1e-12)
ck("b3", ev(loan(0.0061, r)) < 0, True)
# cure observed: arrears 10 cured fully in 2034 -> loss share 0 -> expected loss falls to the floor, hazard is kept
e.HIST[2034] = dict(A=0., inc=60.)
r2 = e.cr_estimate(2035)
ck("c1", r2["cured_cum"], 10.); ck("c2", r2["cure_share"], 1.0); ck("c3", r2["loss_given"], 0.0); ck("c4", r2["status"], "CURE_OBSERVED")
ck("c5", r2["exposure_years"], 150.)                                # 70 + 80 (prior-year principal of 2034)
ck("c6", r2["el_annual"], 0.0001); ck("c7", r2["p_cum"], float(1 - F(14, 15) ** 5), 1e-15)
# partial cure: arrears 10 -> 4 : cure share 0.6
reset()
for y, a, i in ((2030, 0., 50.), (2031, 10., 60.), (2032, 4., 55.)): e.HIST[y] = dict(A=a, inc=i)
r3 = e.cr_estimate(2033)
ck("p1", r3["cure_share"], 0.6, 1e-15); ck("p2", r3["loss_given"], 0.2, 1e-15)
# zero-exposure years add nothing: lending stops, history does not return to clean
reset()
for y, a, i in ((2030, 0., 50.), (2031, 10., 60.), (2032, 0., 50.), (2033, 0., 0.), (2034, 0., 0.), (2035, 0., 0.)): e.HIST[y] = dict(A=a, inc=i)
r4 = e.cr_estimate(2036); r4b = e.cr_estimate(2034)
ck("z1", r4["new_cum"], 10.); ck("z2", r4["exposure_years"], 50. + 60. + 50.)   # exposure = prior-year principal 0+50+60+50 ... no zero-year terms
ck("z3", r4["hazard"], 10 / 160, 1e-15); ck("z4", r4["hazard"] is not None and r4["hazard"] > 0, True)
# float jitter below 1e-9 is neither a cure nor a delinquency
reset()
for y, a, i in ((2030, 0., 50.), (2031, 10., 60.), (2032, 10. + 4e-10, 60.), (2033, 10. - 4e-10, 60.)): e.HIST[y] = dict(A=a, inc=i)
r5 = e.cr_estimate(2034)
ck("j1", r5["new_cum"], 10.); ck("j2", r5["cured_cum"], 0.); ck("j3", r5["status"], "CURE_NOT_YET_OBSERVED")
# once-only recording
reset(); e.record_accepted(2040, 5., 20., [dict(year=2039, principal=30., paid=10.), dict(year=2038, principal=10., paid=10.)])
ck("r1", raises(lambda: e.record_accepted(2040, 5., 20., [])), True)
ck("r2", e.OPEN_COHORTS, [(2039, 20.)])                           # fully repaid cohort dropped
e.record_quote(2041, 0.05, 0.); ck("r3", 2041 in e.QUOTE, False)  # no draw -> no quote stored
e.record_quote(2039, 0.0597335, 12.); ck("r4", e.QUOTE[2039], 0.0597335)
# premium interest on the outstanding principal of cohorts drawn above the booked rate
reset(); e.OPEN_COHORTS[:] = [(2036, 100.), (2037, 50.), (2038, 30.)]; e.QUOTE.update({2036: 0.0597335, 2037: 0.0061})
ck("i1", e.premium_interest(), 100. * (0.0597335 - 0.0061), 1e-12)   # 2037 at booked rate -> 0; 2038 has no quote -> booked
e.QUOTE[2038] = 0.0050; ck("i2", e.premium_interest(), 100. * (0.0597335 - 0.0061), 1e-12)   # a quote below booked adds nothing (never a rebate)
reset(); ck("i3", e.premium_interest(), 0.)
# firm hurdle
ck("u1", e.firm_return(40., 2000.), 0.02, 1e-15); ck("u2", e.firm_return(40., 0.), None); ck("u3", e.firm_return(-5., 2000.), -0.0025, 1e-15)
ck("u4", e.firm_accepts(0.0061, 0.02), True); ck("u5", e.firm_accepts(0.0597, 0.02), False); ck("u6", e.firm_accepts(0.02, 0.02), True)
ck("u7", e.firm_accepts(0.0061, -0.0025), False); ck("u8", raises(lambda: e.firm_accepts(0.0061, None)), True)
# opening return: latest accepted year strictly before the decision year
reset(); ck("o0", e.opening_return(2040), None)
e.record_accepted(2038, 0., 10., []); e.record_return(2038, 30., 1500.); e.record_accepted(2039, 0., 10., []); e.record_return(2039, 40., 1600.)
ck("o5", raises(lambda: e.record_return(2039, 1., 1.)), True); ck("o6", raises(lambda: e.record_return(2050, 1., 1.)), True)
ck("o1", e.opening_return(2040), 0.025, 1e-15); ck("o2", e.opening_return(2039), 0.02, 1e-15); ck("o3", e.opening_return(2038), None)   # 2039 seen from 2039: only 2038 (30/1500)
e.record_accepted(2040, 0., 10., [])                                  # a year without return data is skipped
ck("o4", e.opening_return(2041), 0.025, 1e-15)
reset()
print(f"tests_cr {n - fails}/{n}")
sys.exit(1 if fails else 0)
