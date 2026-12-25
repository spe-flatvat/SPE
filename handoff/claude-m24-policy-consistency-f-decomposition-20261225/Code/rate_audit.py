"""Independent re-derivation of the formal consumption-tax rates (from the formal texts and the enacted law) compared with the EFFECTIVE rates written by
the runs (Policy_Tax.csv).  Usage: rate_audit.py RUNS_DIR OUT_CSV.  The expectation functions below are written from the texts, not imported from tax_policy.py.
Legal rate = statutory national+local rate for a month; annual-equivalent rate = the year-average conversion used by the annual model (an approximation)."""
import sys, os, csv
import pandas as pd
runs, out = sys.argv[1:3]
def months_in_law(y):                      # 2027-04 .. 2029-03 inclusive
    lo, hi = max(y * 12 + 1, 2027 * 12 + 4), min(y * 12 + 12, 2029 * 12 + 3); return max(0, hi - lo + 1)
def food_sq(y, mode):
    if mode == "OFF": return 0.08
    if mode == "LAW": m = months_in_law(y); return (m * 0.01 + (12 - m) * 0.08) / 12
    if mode == "LAW_YEAR": return 0.01 if y in (2027, 2028) else 0.08     # fiscal-year reading: FY2027 and FY2028 fully at 1 %
def exp_rates(policy, y, mode, f_start="JAN"):
    if policy == "SQ": return 0.10, food_sq(y, mode)
    if policy == "N3":
        planned = {2030: .10, 2032: .12, 2034: .15, 2038: .18, 2040: .20}
        std = max([r for k, r in planned.items() if k <= y], default=.10)
        return std, (food_sq(y, mode) if y < 2030 else None)          # None = equals the executed standard rate (review mechanism, WORK_ASSUMPTION)
    if policy == "F":
        std = .10 if y < 2030 else (.08 if y < 2033 else .05)
        if y >= 2033: return .05, .05
        if y >= 2030: return .08, .08
        own = .01 if y >= 2027 else .08
        if f_start == "APR" and y == 2027: own = (9 * .01 + 3 * .08) / 12
        return .10, min(own, food_sq(y, mode)) if mode != "OFF" else own
cases = [("G0Q", "SQ", "OFF", "JAN"), ("W0Q", "SQ", "LAW", "JAN"), ("M24YQ0", "SQ", "LAW_YEAR", "JAN"), ("G0F", "F", "OFF", "JAN"), ("W0F", "F", "LAW", "JAN"),
         ("M24FA0", "F", "OFF", "APR"), ("G0N", "N3", "OFF", "JAN"), ("W0N", "N3", "LAW", "JAN"), ("M24YN0", "N3", "LAW_YEAR", "JAN")]
rows = []
for tag, pol, mode, fs in cases:
    p = os.path.join(runs, "X_" + tag, "Policy_Tax.csv")
    if not os.path.exists(p): continue
    d = pd.read_csv(p).set_index("year")
    for y in d.index:
        es, ef = exp_rates(pol, int(y), mode, fs)
        rs, rf = float(d.loc[y, "rate_standard"]), float(d.loc[y, "rate_food"])
        if ef is None: ef = rs
        rows.append(dict(case=tag, policy=pol, law_mode=mode, f_start=fs, year=int(y), expected_standard=es, effective_standard=rs, expected_food=ef, effective_food=rf,
                         match=(abs(es - rs) < 1e-12 and abs(ef - rf) < 1e-12), price_factor=float(d.loc[y, "price_factor"]), identified_vat=float(d.loc[y, "identified_vat"])))
pd.DataFrame(rows).to_csv(out, index=False, float_format="%.10g", lineterminator="\n")
r = pd.DataFrame(rows); print(r.groupby("case").match.agg(["sum", "count"]))
