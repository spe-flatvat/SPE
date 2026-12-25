"""M24h unit and static tests on SYNTHETIC data (not model results).  static_tests.py STAGE FCE_CODE_DIR   (run from the delivery root)."""
import os, sys, random
import pandas as pd
stage, fce_dir = sys.argv[1], sys.argv[2]
sys.path.insert(0, stage); sys.path.append(fce_dir)
for k in ("SPE_PERSONAL_TAX", "SPE_RECOVERY", "SPE_HH_PRICE_RULE"): os.environ.pop(k, None)
import fce, HouseholdPrice as hp, VolumeMeasure as vm
from NativeROW import engine_step
out = []
def ok(i, d, b, v=""): out.append([i, d, "PASS" if b else "FAIL", v]); print(out[-1][2], i, d, v)

# ---- price / volume: fixed quantity, only the consumer price factor moves
rows = []
m, d, Q, other = 0.1928, 1.2, 300.0, 350.0
for pf in (1.0, 0.958904, 1.09589):
    C = Q * d * pf; g = other + (1 - m) * C
    wedge, real = vm.measure(g, C, m, pf, d)
    old_m24g = (g - C * (1 - 1 / pf)) / d
    rows.append(dict(test="FIXED_QUANTITY", factor=pf, nominal_consumption=C, nominal_gdp=g, real_current=g / d, real_m24g_measure=old_m24g, real_constant_price=real))
S = pd.DataFrame(rows)
spread = lambda c: float(S[c].max() - S[c].min())
ok("V1", "fixed quantity: constant-base-price real GDP does not move with the tax wedge", spread("real_constant_price") < 1e-9, f"spread {spread('real_constant_price'):.1e}")
ok("V2", "fixed quantity: the CURRENT real GDP (nominal / d) does move (price counted as volume)", spread("real_current") > 1.0, f"spread {spread('real_current'):.3f}")
ok("V3", "fixed quantity: the M24g measure also moves (import share not handled)", spread("real_m24g_measure") > 1.0, f"spread {spread('real_m24g_measure'):.3f}")
S.to_csv("Data/Volume_Static_Test_M24h.csv", index=False, float_format="%.12g")
# ---- behaviour: fixed money target, limit and cash
rows = []
for rule in ("", "PARTIAL_05", "NOMINAL_BUDGET"):
    os.environ["SPE_HH_PRICE_RULE"] = rule
    for pf in (0.958904, 1.0, 1.09589):
        T, avail, limit0 = 300.0, 310.0, 305.0
        fac = hp.budget_factor(pf); des = T * fac; lim = min(avail, limit0 * fac); fin = min(des, lim)
        rows.append(dict(rule=rule or "REAL_QUANTITY", factor=pf, money_target=T, desired_nominal=des, financed_nominal=fin, unfinanced=des - fin,
                         available_cash=avail, desired_quantity=des / pf, financed_quantity=fin / pf, money_left_from_target=T - des))
os.environ.pop("SPE_HH_PRICE_RULE")
H = pd.DataFrame(rows); H.to_csv("Data/Household_Response_Static_M24h.csv", index=False, float_format="%.12g")
e = {"REAL_QUANTITY": 0.0, "PARTIAL_05": 0.5, "NOMINAL_BUDGET": 1.0}
err = max(abs(r.desired_quantity - 300.0 * r.factor ** (-e[r["rule"]] if isinstance(r, dict) else -e[r.rule])) for r in H.itertuples())
ok("B1", "desired quantity = target x factor^-epsilon for epsilon 0, 0.5, 1", err < 1e-9, f"max {err:.1e}")
ok("B2", "financed spending never exceeds available cash; unfinanced is recorded", bool((H.financed_nominal <= H.available_cash + 1e-12).all() and (H.unfinanced >= -1e-12).all()))

# ---- recovery
def line(y, payee, item, x, payer="NFC"): return dict(year=y, payer=payer, payee=payee, item=item, amount=x, out=x)
def run(rule, cash, arrears, claims=()):
    if rule: os.environ["SPE_RECOVERY"] = rule
    else: os.environ.pop("SPE_RECOVERY", None)
    engine_step.cache_clear(); step = engine_step("PROPORTIONAL")
    dep = dict(cash) if isinstance(cash, dict) else {"NFC": cash}
    e = fce.Engine({2040: list(claims), 2041: []}, {2040: {}, 2041: {}}, dep, fce.Opts(repay=True), arrears0=arrears)
    step(e, 2040); return e, step
def got(e, key=lambda r: (r[2], r[3], r[4])):
    a = {}
    for r in e.repay_lines: a[key(r)] = a.get(key(r), 0.0) + r[5]
    return a
base = [line(2037, "GOV", "consumption_tax", 4.0), line(2037, "CLR", "transfer", 2.0), line(2038, "GOV", "consumption_tax", 6.0)]
results = []
for rule in ("", "NAME_REVERSED", "PRO_RATA"):
    e, _ = run(rule, 3.0, base); g = got(e)
    results.append(dict(rule=rule or "CURRENT", gov=sum(v for k, v in g.items() if k[0] == "GOV"), clr=sum(v for k, v in g.items() if k[0] == "CLR"), younger=g.get(("GOV", "consumption_tax", 2038), 0.0), payer_cash_left=e.dep["NFC"]))
R = pd.DataFrame(results).set_index("rule"); print(R)
ok("R1", "current order depends on names: swapping the comparison direction moves the money", abs(R.gov["CURRENT"] - 1) < 1e-12 and abs(R.gov["NAME_REVERSED"] - 3) < 1e-12)
ok("R2", "pro rata inside the oldest year: 4:2; younger year gets nothing", abs(R.gov["PRO_RATA"] - 2) < 1e-12 and abs(R.clr["PRO_RATA"] - 1) < 1e-12 and R.younger["PRO_RATA"] == 0)
ok("R3", "cash conserved", all(abs(R.payer_cash_left[i]) < 1e-12 and abs(R.gov[i] + R.clr[i] - 3) < 1e-12 for i in R.index))
e, _ = run("PRO_RATA", 0.0, base); ok("R4", "zero cash: nothing recovered", not e.repay_lines)
e, step = run("PRO_RATA", 100.0, base); n = len(e.repay_lines); step(e, 2041)
ok("R5", "no over-recovery and no second recovery", abs(e.dep["NFC"] - 88) < 1e-12 and len(e.repay_lines) == n and all(x["out"] >= -1e-12 for x in e.arrears))
e, _ = run("PRO_RATA", 5.0, [line(2037, "GOV", "consumption_tax", 4.0)], [("NFC", "HH", "wage", 5.0)])
ok("R6", "current claims still come before old claims", not e.repay_lines)
# relabelling: random names for payers/payees/items, chains through payers, random list order
def chain():
    return [line(2036, "B", "x", 5.0, "A"), line(2037, "C", "x", 3.0, "A"), line(2036, "C", "y", 4.0, "B"), line(2036, "A", "z", 2.0, "B"), line(2037, "D", "y", 9.0, "C"), line(2036, "D", "x", 1.0, "C")]
def canon(rule, seed):
    rng = random.Random(seed); names = ["A", "B", "C", "D"]; new = dict(zip(names, rng.sample(["p", "q", "r", "s"], 4))); it = dict(zip("xyz", rng.sample(["k", "l", "m"], 3)))
    arr = [dict(x, payer=new[x["payer"]], payee=new[x["payee"]], item=it[x["item"]]) for x in chain()]; rng.shuffle(arr)
    e, _ = run(rule, {new["A"]: 6.0, new["B"]: 0.5, new["C"]: 0.0, new["D"]: 0.0}, arr)
    back = {v: k for k, v in new.items()}; bi = {v: k for k, v in it.items()}
    return {(back[x["payer"]], back[x["payee"]], bi[x["item"]], x["year"]): x["out"] for x in e.arrears}   # open balance per original claim
for rule in ("", "PRO_RATA"):
    base_ = canon(rule, 0); spread_ = max(abs(canon(rule, s)[k] - base_[k]) for s in range(1, 40) for k in base_)
    ok("R7" if rule else "R7c", f"relabel and reorder, chained payers ({rule or 'CURRENT'}): " + ("creditor balances invariant" if rule else "creditor balances change (order dependence exists)"), spread_ < 1e-9 if rule else spread_ > 1e-6, f"max difference {spread_:.3g}")
os.environ.pop("SPE_RECOVERY", None)
pd.DataFrame(out, columns=["id", "check", "status", "value"]).to_csv("Results/Static_Tests.csv", index=False)
print("TOTAL", sum(r[2] == "PASS" for r in out), "/", len(out))
