"""Small independent expectations for the M23 food-VAT candidate (hand-derived). Usage: tests_m23.py [STAGE_DIR]"""
import os, sys, importlib
stage = sys.argv[1] if len(sys.argv) > 1 else "."
sys.path.insert(0, os.path.abspath(stage))
import tax_policy as t
ok = bad = 0
def ck(name, got, want, tol=1e-12):
    global ok, bad
    good = abs(got - want) <= tol if isinstance(want, float) or isinstance(got, float) else got == want
    if good: ok += 1
    else: bad += 1; print("FAIL", name, got, want)
def raises(f):
    try: f()
    except ValueError: return True
    return False
def setenv(m="", fs="JAN"):
    os.environ["SPE_M23_FOOD_VAT"] = m; os.environ["SPE_M23_F_START"] = fs
# 1 months of the statutory period inside each calendar year (April 2027 .. March 2029)
for y, m in {2026: 0, 2027: 9, 2028: 12, 2029: 3, 2030: 0}.items(): ck(f"months{y}", t.law_months(y), m)
# 2 OFF: previous fixed premise
setenv()
for y in (2026, 2027, 2028, 2029, 2030): ck(f"sq_off{y}", t.rate_sq(y, "FOOD"), 0.08); ck(f"n3_off{y}", t.rate_n3(y, "FOOD", 0.10 if y >= 2030 else 0.10) , 0.08 if y < 2030 else 0.10)
ck("f_off2027", t.rate_f(2027, "FOOD"), 0.01); ck("f_off2029", t.rate_f(2029, "FOOD"), 0.01); ck("f_off2030", t.rate_f(2030, "FOOD"), 0.08)
# 3 LAW: month-weighted (hand-derived: (9*1+3*8)/12 = 2.75 ; 1 ; (3*1+9*8)/12 = 6.25), standard rate untouched
setenv("LAW")
ck("sq2026", t.rate_sq(2026, "FOOD"), 0.08); ck("sq2027", t.rate_sq(2027, "FOOD"), 0.0275); ck("sq2028", t.rate_sq(2028, "FOOD"), 0.01)
ck("sq2029", t.rate_sq(2029, "FOOD"), 0.0625); ck("sq2030", t.rate_sq(2030, "FOOD"), 0.08); ck("sq_std", t.rate_sq(2028, "STD"), 0.10)
ck("n3_2027", t.rate_n3(2027, "FOOD", 0.10), 0.0275); ck("n3_2029", t.rate_n3(2029, "FOOD", 0.10), 0.0625)
ck("n3_2030_own", t.rate_n3(2030, "FOOD", 0.10), 0.10)          # N3 reform starts 2030: its own path (reduced rate abolished) is untouched
ck("n3_std", t.rate_n3(2028, "STD", 0.10), 0.10)
# 4 F: own path is lower than or equal to the statute in every year -> no double reduction (law adds nothing below F's own rate)
for y in range(2026, 2036): setenv("LAW"); a = t.rate_f(y, "FOOD"); setenv(); ck(f"f_law_eq_{y}", a, t.rate_f(y, "FOOD"))
setenv("LAW", "APR")
ck("f_apr2027", t.rate_f(2027, "FOOD"), 0.0275); ck("f_apr2028", t.rate_f(2028, "FOOD"), 0.01); ck("f_apr2029", t.rate_f(2029, "FOOD"), 0.01); ck("f_apr2030", t.rate_f(2030, "FOOD"), 0.08)
setenv("", "APR"); ck("f_apr_only2027", t.rate_f(2027, "FOOD"), 0.0275)
# 5 LAW_YEAR sensitivity
setenv("LAW_YEAR")
ck("y2026", t.rate_sq(2026, "FOOD"), 0.08); ck("y2027", t.rate_sq(2027, "FOOD"), 0.01); ck("y2028", t.rate_sq(2028, "FOOD"), 0.01); ck("y2029", t.rate_sq(2029, "FOOD"), 0.08)
# 6 invalid switches are rejected, no silent fallback
setenv("XX"); ck("bad_mode", raises(lambda: t.rate_sq(2027, "FOOD")), True)
setenv("", "XX"); ck("bad_fstart", raises(lambda: t.rate_f(2027, "FOOD")), True)
setenv()
# 7 price conversion of the tax-inclusive gross: tax = g*r/(1+r); 100 at 1 % -> 100/101, at 8 % -> 8/1.08
ck("vat1", t.vat_in_gross(100.0, 0.01), 100 * 0.01 / 1.01)
ck("vat8", t.vat_in_gross(100.0, 0.08), 100 * 0.08 / 1.08)
# 8 vat_year: food base 25 % of gross 400 -> food gross 100, standard 300; SQ law 2027: 300*.1/1.1 + 100*.0275/1.0275
setenv("LAW")
v = t.vat_year("SQ", 2027, {t.STD: 300.0, t.FOOD: 100.0, t.EDU: None, t.LAND: None, t.RENT: None})
ck("vat_year_sq2027", v["total"], 300 * 0.1 / 1.1 + 100 * 0.0275 / 1.0275, 1e-9)
setenv("LAW"); v = t.vat_year("F", 2028, {t.STD: 300.0, t.FOOD: 100.0, t.EDU: None, t.LAND: None, t.RENT: None})
ck("vat_year_f2028", v["total"], 300 * 0.1 / 1.1 + 100 * 0.01 / 1.01, 1e-9)
setenv()
print(f"tests_m23 {ok}/{ok+bad}"); sys.exit(1 if bad else 0)
