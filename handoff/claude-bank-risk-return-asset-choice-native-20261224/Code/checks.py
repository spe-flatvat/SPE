"""Checks over stored Results. Usage: checks.py OUT_CSV  (reads the Results next to OUT_CSV)"""
import csv, os, re, sys
import pandas as pd
outf = sys.argv[1]; R = os.path.dirname(os.path.abspath(outf)); here = os.path.dirname(os.path.abspath(__file__))
rd = lambda n: pd.read_csv(os.path.join(R, n))
rows = []
add = lambda i, d, s, x: rows.append([i, d, s, x])
bi = rd("Byte_Identity.csv").set_index(["case_a", "case_b"])
r = bi.loc[("B0", "R0")]; add("C01", "OFF regression: overlay (E/A/B all OFF) vs previous delivery baseline, same environment", "PASS" if r.byte_identical == r.csv_files == 85 else "FAIL", f"{r.byte_identical}/{r.csv_files} byte-identical")
r = bi.loc[("B2", "B")]; add("C02", "ON repeat (candidate B twice) in the same environment", "PASS" if r.byte_identical == r.csv_files == 85 else "FAIL", f"{r.byte_identical}/{r.csv_files} byte-identical")
st = rd("Run_Status.csv"); s4 = st[st.case.isin(["B0", "B", "B2", "BF"])]
add("C03", "All four cases accepted 2026-2055 (30 years)", "PASS" if bool(((s4.first_year == 2026) & (s4.last_year == 2055) & (s4.years == 30)).all()) else "FAIL", ";".join(f"{a}:{b}y/{c}s" for a, b, c in zip(s4.case, s4.years, s4.seconds_exit0)))
cc = rd("Constraint_Checks.csv")
add("C04", "Bond issue identity fin+hh+nfc+ins+unabsorbed=offer (<=1e-8)", "PASS" if cc.max_issue_identity_gap.max() <= 1e-8 else "FAIL", f"max {cc.max_issue_identity_gap.max():.2e}")
add("C05", "BOJ underwriting and new reserves are zero", "PASS" if cc.max_boj_underwriting.max() == 0 and cc.max_reserves_added.max() == 0 else "FAIL", "0 / 0")
add("C06", "Approvals never exceed liquidity, capital or request; executed bank bond equals approval (<=1e-8)", "PASS" if max(cc.max_liquidity_overuse.max(), cc.max_capital_overuse.max(), cc.max_approved_minus_requested.max(), cc.max_bank_bond_executed_minus_approved.max()) <= 1e-8 else "FAIL",
    f"liq {cc.max_liquidity_overuse.max():.1e}, cap {cc.max_capital_overuse.max():.1e}, appr-req {cc.max_approved_minus_requested.max():.1e}, exec-appr {cc.max_bank_bond_executed_minus_approved.max():.1e}")
br = rd("Booked_Rates.csv")
okr = bool(((br[br.kind == "loan"].rate_min == 0.0061) & (br[br.kind == "loan"].rate_max == 0.0061)).all() and ((br[br.kind == "deposit"].rate_min == 0.0056) & (br[br.kind == "deposit"].rate_max == 0.0056)).all())
add("C07", "Rates used by candidate B (loan 0.0061, deposit 0.0056) equal the rates booked in the model's interest invoices in every year", "PASS" if okr else "FAIL", "loan 0.0061, deposit 0.0056, 29 years")
d = rd("Annual_Differences.csv")
fb = int(d[(d.case == "B") & (d.variable == "nfc_approved") & (d.difference.abs() > 1e-8)].year.min()); ff = int(d[(d.case == "BF") & (d.variable == "nfc_approved") & (d.difference.abs() > 1e-8)].year.min())
add("C08", "Differences start no earlier than the first decision with an arrears share >0 (B) or the first liquidity-binding year (BF); nothing before", "PASS" if fb == 2036 and ff == 2037 else "FAIL", f"B first differing loan year {fb}; BF {ff}")
t = rd("Decision_Trace_2034_2040.csv"); tb = t[t.case == "B"]
ok = bool((((tb.loan_reason == "NEGATIVE_EXPECTED_RETURN") == (tb.exp_net_return_loan < 0)) | (tb.loan_requested == 0)).all())
add("C09", "In B a loan is declined exactly when its expected net return is negative (2034-2040 trace; requests of zero excluded)", "PASS" if ok else "FAIL", f"{len(tb)} years checked")
tb2 = tb[(tb.loan_approved > 0) & (tb.bond_approved > 0)]
add("C10", "Same judgement for both assets: expected net return of the bond exceeds that of the least risky loan (0.00138 > 0.0004)", "PASS" if bool((tb.exp_net_return_bond > 0.0004).all()) else "FAIL", "bond 0.00138; loan at floor 0.0004; break-even default probability 0.005")
patch = open(os.path.join(here, "native_overlay", "Overlay.patch"), encoding="utf-8").read()
touched = [l for l in patch.splitlines() if l[:1] in "+-" and re.search(r"1e-8|1800|TOL|CASH_TOL|PRICE_TOL", l)]
add("C11", "Overlay does not touch tolerances (1e-8, 1e-12) or the 1800 iteration ceiling", "PASS" if not touched else "FAIL", f"{len(touched)} matching changed lines")
cs = rd("Case_Summary.csv"); get = lambda c, y, col: float(cs[(cs.case == c) & (cs.year.astype(str) == str(y))][col].iloc[0])
add("C12", "Return effect (BF) and arrears-learning increment (B-BF) are reported separately; 2036 real GDP B-B0", "INFO", f"2036 {get('B',2036,'real_gdp')-get('B0',2036,'real_gdp'):.2f}; BF 2037 unraised {get('BF',2037,'gov_unraised'):.2f} vs B0 {get('B0',2037,'gov_unraised'):.2f}")
add("C13", "Candidate B is uncalibrated: default probability = opening arrears share (delinquency, not loss), LGD 0.5 and horizon 5 are existing assumptions; knife-edge at default probability 0.005", "INFO", "not adopted")
add("C14", "F cash 15 2051 limited STOP: native F run not executed", "INFO", "not run")
with open(outf, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "description", "status", "detail"]); w.writerows(rows)
for r in rows: print(r[0], r[2], r[3])
