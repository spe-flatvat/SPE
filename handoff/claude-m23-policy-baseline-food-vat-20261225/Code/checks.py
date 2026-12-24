"""Checks over stored Results. Usage: checks.py OUT_CSV  (reads the Results next to OUT_CSV)"""
import csv, os, re, sys
import pandas as pd
outf = sys.argv[1]; R = os.path.dirname(os.path.abspath(outf)); here = os.path.dirname(os.path.abspath(__file__))
rd = lambda n: pd.read_csv(os.path.join(R, n))
rows = []
add = lambda i, d, s, x: rows.append([i, d, s, x])
bi = rd("Byte_Identity.csv").set_index(["case_a", "case_b"])
def ident(a, b): r = bi.loc[(a, b)]; return r.byte_identical == r.csv_files == 85, f"{r.byte_identical}/{r.csv_files}"
ok, x = ident("M0", "CR0"); add("C01", "OFF regression: all M23 switches OFF vs latest fixed baseline CR0 (85 CSV byte hashes)", "PASS" if ok else "FAIL", x)
ok1, x1 = ident("SQL2", "SQL"); ok2, x2 = ident("N3L2", "N3L"); add("C02", "Repeat runs identical (SQ+law, N3+law)", "PASS" if ok1 and ok2 else "FAIL", f"SQL2/SQL {x1}; N3L2/N3L {x2}")
ok, x = ident("FL", "F0"); add("C03", "F + law == F alone, 85 CSV byte-identical: the statute adds nothing below F's own food rate (no double reduction)", "PASS" if ok else "FAIL", x)
st = rd("Run_Status.csv")
add("C04", "All 11 cases accepted 2026-2055 (30 years), 85 CSV files each", "PASS" if len(st) == 11 and bool(((st.first_year == 2026) & (st.last_year == 2055) & (st.years == 30) & (st.csv_files == 85)).all()) else "FAIL", ";".join(f"{a}:{b}s" for a, b in zip(st.case, st.seconds)))
cc = rd("Constraint_Checks.csv")
add("C05", "Bond issue identity <=1e-8; BOJ underwriting 0; new reserves 0", "PASS" if cc.max_issue_identity_gap.max() <= 1e-8 and cc.max_boj_underwriting.max() == 0 and cc.max_reserves_added.max() == 0 else "FAIL", f"gap {cc.max_issue_identity_gap.max():.1e}")
ac = rd("Annual_Cases.csv").set_index(["case", "year"])
exp = {"M0": {2027: .08, 2028: .08, 2029: .08, 2030: .08}, "SQL": {2027: .0275, 2028: .01, 2029: .0625, 2030: .08}, "SQY": {2027: .01, 2028: .01, 2029: .08, 2030: .08},
       "F0": {2027: .01, 2028: .01, 2029: .01, 2030: .08}, "FL": {2027: .01, 2028: .01, 2029: .01, 2030: .08}, "FA": {2027: .0275, 2028: .01, 2029: .01, 2030: .08}, "FLA": {2027: .0275, 2028: .01, 2029: .01, 2030: .08},
       "N30": {2027: .08, 2028: .08, 2029: .08, 2030: .10}, "N3L": {2027: .0275, 2028: .01, 2029: .0625, 2030: .10}}
bad = [(c, y) for c, d in exp.items() for y, v in d.items() if abs(ac.loc[(c, y), "rate_food"] - v) > 1e-12]
add("C06", "Food rate actually used by the model equals the hand-derived path for 2027-2030 in all cases (months 9/12/3 weighting; 2.75/1/6.25%)", "PASS" if not bad else "FAIL", f"{sum(len(d) for d in exp.values())} points, mismatches {bad}")
pf = rd("Price_Factor_Check.csv"); add("C07", "Price factor equals (1+0.75 r_std+0.25 r_food)/(1.1-0.005) independently re-derived", "PASS" if pf.abs_diff.max() <= 1e-12 else "FAIL", f"max {pf.abs_diff.max():.1e}, {len(pf)} rows")
vi = rd("VAT_Identity_Check.csv"); add("C08", "Identified VAT = household market consumption x (0.75 r/(1+r) std + 0.25 r/(1+r) food) (same base, one accrual)", "PASS" if vi.abs_diff.max() <= 1e-8 else "FAIL", f"max {vi.abs_diff.max():.1e}, {len(vi)} rows")
d = rd("Annual_Differences.csv"); g = lambda comp, v, y: float(d[(d.comparison == comp) & (d.variable == v) & (d.year == y)].difference.iloc[0])
add("C09", "Statute effect starts in its first period: SQ+law vs SQ 2027 food rate -5.25pp, real GDP unchanged in 2027 (annual timing), cash VAT lower", "PASS" if abs(g("common law effect on SQ", "rate_food", 2027) + .0525) < 1e-12 and abs(g("common law effect on SQ", "real_gdp", 2027)) < 1e-9 and g("common law effect on SQ", "cash", 2027) < 0 else "FAIL", f"cash {g('common law effect on SQ','cash',2027):.3f}; 2028 {g('common law effect on SQ','cash',2028):.3f}; 2029 {g('common law effect on SQ','cash',2029):.3f}")
add("C10", "Statute effect on the rate ends: no rate difference from 2030 (SQ+law, N3+law)", "PASS" if all(abs(g(c, "rate_food", y)) < 1e-12 for c in ("common law effect on SQ", "common law effect on N3") for y in (2030, 2031, 2035, 2055)) else "FAIL", "2030/31/35/55")
add("C11", "N3 and SQ receive the same common statute effect in 2027-2029 (identical state until N3's own 2030 start)", "PASS" if all(abs(g("common law effect on SQ", v, y) - g("common law effect on N3", v, y)) < 1e-9 for v in ("cash", "price_factor") for y in (2027, 2028, 2029)) else "FAIL", "cash, price factor 2027-2029")
patch = open(os.path.join(here, "native_overlay", "Overlay.patch"), encoding="utf-8").read()
touched = [l for l in patch.splitlines() if l[:1] in "+-" and re.search(r"1e-8|1800|TOL|CASH_TOL|PRICE_TOL", l)]
add("C12", "Overlay does not touch tolerances or the 1800 iteration ceiling", "PASS" if not touched else "FAIL", f"{len(touched)} matching changed lines")
add("C13", "Long-horizon differences (2031+) are NOT attributable to the 2027-2029 statute alone: they include the model's existing credit/loan knife-edge dynamics (previous deliveries: 2036 loan stop). Tax-rate effects are reported for 2026-2030", "INFO", "see Report")
add("C14", "Month weighting assumes a uniform monthly taxable base; the 2.75/1/6.25% values are model approximations, not statutory rates. Transitional measures (advance contracts, interim-return special) are not modelled", "INFO", "Owner decision on annual approximation")
add("C15", "Support payment (就業者負担軽減支援金), local special grant, other 2027 tax measures, long-term-care changes are not implemented (reported as follow-up)", "INFO", "Policy_Assumptions section 4")
add("C16", "F cash 15 2051 limited STOP: native F run of that case not executed", "INFO", "not run")
with open(outf, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "description", "status", "detail"]); w.writerows(rows)
for r in rows: print(r[0], r[2], r[3])
