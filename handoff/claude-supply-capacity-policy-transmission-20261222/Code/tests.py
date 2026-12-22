"""Hand vectors fixed BEFORE the first run (expected values derived by hand, shown in comments)."""
import sys, math
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import supply_cap as s
n = 0; bad = []
def eq(name, got, want, tol=1e-9):
    global n; n += 1
    if want is None: ok = got is None
    elif isinstance(want, (list, tuple)): ok = got is not None and len(got) == len(want) and all(abs(a - b) <= tol for a, b in zip(got, want))
    elif isinstance(want, (str, bool)): ok = got == want
    else: ok = got is not None and abs(got - want) <= tol
    if not ok: bad.append((name, got, want))
# 1 employed = 100*.5 + 200*.25 = 100 ; None rate -> None (unidentified, not 0)
eq("emp", s.employed_by_band([100, 200], [.5, .25]), 100.)
eq("emp_none", s.employed_by_band([100, 200], [.5, None]), None)
# 2 raise to reference: idx 2,3 raised to rate[1]=.8; never lowered
eq("raise1", s.raise_rates_to_reference([.9, .8, .6, .4, .2], [2, 3], 1), [.9, .8, .8, .8, .2])
eq("raise2", s.raise_rates_to_reference([.9, .5, .6], [2], 1), [.9, .5, .6])
# 3 log effects: ln1.1=0.0953101798 ; .65*that=0.0619516169 ; +.35*ln2=0.2426015133 -> 0.3045531302
eq("dlnL", s.labor_log_effect(110., 100.), 0.09531017980432493)
eq("dlnC_l", s.capacity_log_effect(math.log(1.1), 0., .35), 0.06195161687281120)
eq("dlnC_lk", s.capacity_log_effect(math.log(1.1), math.log(2.), .35), 0.30455313020281120, 1e-9)
eq("dlnL_none", s.labor_log_effect(None, 100.), None)
# 4 formation split
eq("split_a", s.formation_split(140., 128.), [128., 12., 0.])
eq("split_b", s.formation_split(120., 128.), [120., 0., 8.])
# 5 capital path: K1=1000*.9+150=1050; K2=1050*.9+50=995 ; excluded [20,10]: 1030, 967
eq("kpath", s.capital_path(1000., .1, [150., 50.]), [1000., 1050., 995.])
eq("kpath_x", s.capital_path(1000., .1, [150., 50.], [20., 10.]), [1000., 1030., 967.])
# 6 pension exposure: ages 65<=a<75 -> 20+30 = 50
eq("expo", s.pension_exposure({60: 10., 65: 20., 70: 30., 75: 40.}, 65, 75), 50.)
# 7 window
eq("w1", s.window_status(2033, 2033, 2038), "DURING"); eq("w2", s.window_status(2032, 2033, 2038), "BEFORE"); eq("w3", s.window_status(2039, 2033, 2038), "AFTER")
# 8 demand excess
eq("ex1", s.demand_excess(612.55402, 575.59242), 612.55402 - 575.59242); eq("ex2", s.demand_excess(500., 575.), 0.); eq("ex3", s.demand_excess(None, 575.), None)
# 9 ledger: trial/commit/discard, duplicate rejection, OFF
L = s.AssetLedger(True)
L.trial("road1", 2030, 10.); eq("l_trial_total", L.total(), 0.)
eq("l_commit", L.commit("road1", 2030), 10.); eq("l_total", L.total(), 10.)
try: L.trial("road1", 2031, 5.); dup = False
except ValueError: dup = True
n += 1
if not dup: bad.append(("dup_reject", dup, True))
L.trial("road2", 2030, 7.); L.discard("road2"); eq("l_discard", L.total(), 10.)
O = s.AssetLedger(False); O.trial("x", 2030, 9.); eq("off_commit", O.commit("x", 2030), 0.); eq("off_total", O.total(), 0.)
print(f"tests {n - len(bad)}/{n}")
for b in bad: print("FAIL", b)
sys.exit(1 if bad else 0)
