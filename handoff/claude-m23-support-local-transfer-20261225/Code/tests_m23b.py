"""Hand-derived expectations: local special grant (tax_policy) and the support-payment ledger. Usage: tests_m23b.py STAGE_DIR"""
import os, sys
stage = sys.argv[1] if len(sys.argv) > 1 else "."
sys.path.insert(0, os.path.abspath(stage)); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tax_policy as t, support_ledger as L
ok = bad = 0
def ck(n, g, w, tol=1e-12):
    global ok, bad
    good = (abs(g - w) <= tol) if isinstance(w, float) else g == w
    if good: ok += 1
    else: bad += 1; print("FAIL", n, g, w)
def raises(f):
    try: f()
    except ValueError: return True
    return False
def env(m="", ltg="", cost=None):
    os.environ["SPE_M23_FOOD_VAT"] = m; os.environ["SPE_M23_LTG"] = ltg
    os.environ.pop("SPE_M23_LTG_COST", None)
    if cost is not None: os.environ["SPE_M23_LTG_COST"] = str(cost)
# grant: 0.22 x (100*0.08/1.08 - 100*r/(1+r)); r=0.0275 (2027), 0.01 (2028), 0.0625 (2029)
env("LAW", "ON")
for y, r in ((2027, 0.0275), (2028, 0.01), (2029, 0.0625)):
    ck(f"grant{y}", t.local_special_grant(y, 100.0), 0.22 * (100 * 0.08 / 1.08 - 100 * r / (1 + r)))
ck("grant2026", t.local_special_grant(2026, 100.0), 0.0); ck("grant2030", t.local_special_grant(2030, 100.0), 0.0); ck("grant2055", t.local_special_grant(2055, 100.0), 0.0)
ck("grant_none_base", t.local_special_grant(2028, None), 0.0)
ck("grant_scales", t.local_special_grant(2028, 250.0), 2.5 * t.local_special_grant(2028, 100.0))
env("LAW_YEAR", "ON"); ck("grant_year_2029", t.local_special_grant(2029, 100.0), 0.0)
env("LAW", "ON", 0.1); ck("grant_cost", t.local_special_grant(2028, 100.0), 0.9 * 0.22 * (100 * 0.08 / 1.08 - 100 * 0.01 / 1.01))
env("LAW", "ON", 1.0); ck("cost_range", raises(lambda: t.local_special_grant(2028, 100.0)), True)
env("", "ON"); ck("ltg_requires_law", raises(lambda: t.local_special_grant(2028, 100.0)), True)
env("LAW", "XX"); ck("ltg_bad", raises(lambda: t.local_special_grant(2028, 100.0)), True)
env("LAW", ""); ck("ltg_off", t.local_special_grant(2028, 100.0), 0.0)
env()
# ledger: national 2/3 of 0.6 = 0.4, rest 0.2 -> pref 0.1; municipality pays 0.6 to households; inter-government flows cancel; consolidated outlay 0.6
fl = L.support_flows(2027, 0.6, 2.0 / 3.0)
ck("nat", fl[0][2], 0.4); ck("pref", fl[1][2], 0.1); ck("hh", fl[2][2], 0.6); ck("consol", L.consolidated_net_spending(fl), 0.6)
ck("alpha1", L.support_flows(2028, 0.6, 1.0)[1][2], 0.0)
ck("outside_2026", L.support_flows(2026, 0.6, 1.0), []); ck("outside_2029", L.support_flows(2029, 0.6, 1.0), [])
ck("alpha_floor", raises(lambda: L.support_flows(2027, 0.6, 0.5)), True)
led = L.Ledger(); led.post(2027, "LAW_SUPPORT", "HH", "MUNICIPALITY", "HH", 0.6)
ck("dup", raises(lambda: led.post(2027, "LAW_SUPPORT", "HH", "MUNICIPALITY", "HH", 0.6)), True)
led.post(2027, "F_REBATE", "HH", "GOV", "HH", 0.0); ck("separate_instruments", len(led.rows), 2)
ck("f_start_after_period", L.F_REBATE_START > L.PERIOD[1], True)
ck("overlap_none_native", L.overlap_with_f_rebate(2027, 0.0), 0); ck("overlap_flag", L.overlap_with_f_rebate(2027, 0.1), 1); ck("overlap_period", L.overlap_with_f_rebate(2035, 0.1), 0)
ck("neg", raises(lambda: led.post(2028, "LAW_SUPPORT", "HH", "A", "B", -1.0)), True)
print(f"tests_m23b {ok}/{ok+bad}"); sys.exit(1 if bad else 0)
