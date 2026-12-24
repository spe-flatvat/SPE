"""Checks over stored Results. Usage: checks.py OUT_CSV  (reads the Results next to OUT_CSV)"""
import csv, os, re, sys
import pandas as pd
outf = sys.argv[1]; R = os.path.dirname(os.path.abspath(outf)); here = os.path.dirname(os.path.abspath(__file__))
rd = lambda n: pd.read_csv(os.path.join(R, n))
rows = []
add = lambda i, d, s, x: rows.append([i, d, s, x])
bi = rd("Byte_Identity.csv").set_index(["case_a", "case_b"])
r = bi.loc[("CR0", "B0")]; add("C01", "OFF regression: all CR switches OFF vs previous delivery baseline B0, 85 CSV byte hashes", "PASS" if r.byte_identical == r.csv_files == 85 else "FAIL", f"{r.byte_identical}/{r.csv_files} byte-identical")
r = bi.loc[("CR2", "CR")]; add("C02", "ON repeat (whole CR twice) in the same environment", "PASS" if r.byte_identical == r.csv_files == 85 else "FAIL", f"{r.byte_identical}/{r.csv_files} byte-identical")
st = rd("Run_Status.csv"); s5 = st[st.case.isin(["CR0", "CRR", "CRP", "CR", "CR2"])]
add("C03", "All five cases accepted 2026-2055 (30 years)", "PASS" if bool(((s5.first_year == 2026) & (s5.last_year == 2055) & (s5.years == 30)).all()) and len(s5) == 5 else "FAIL", ";".join(f"{a}:{b}y/{c}s" for a, b, c in zip(s5.case, s5.years, s5.seconds_exit0)))
cc = rd("Constraint_Checks.csv"); cc = cc[cc.case.isin(["CR0", "CRR", "CRP", "CR", "CR2"])]
add("C04", "Bond issue identity fin+hh+nfc+ins+unabsorbed=offer (<=1e-8)", "PASS" if cc.max_issue_identity_gap.max() <= 1e-8 else "FAIL", f"max {cc.max_issue_identity_gap.max():.2e}")
add("C05", "BOJ underwriting and new reserves are zero", "PASS" if cc.max_boj_underwriting.max() == 0 and cc.max_reserves_added.max() == 0 else "FAIL", "0 / 0")
add("C06", "Approvals never exceed liquidity, capital or request; executed bank bond equals approval (<=1e-8)", "PASS" if max(cc.max_liquidity_overuse.max(), cc.max_capital_overuse.max(), cc.max_approved_minus_requested.max(), cc.max_bank_bond_executed_minus_approved.max()) <= 1e-8 else "FAIL",
    f"liq {cc.max_liquidity_overuse.max():.1e}, cap {cc.max_capital_overuse.max():.1e}, appr-req {cc.max_approved_minus_requested.max():.1e}, exec-appr {cc.max_bank_bond_executed_minus_approved.max():.1e}")
t = rd("Credit_Trace_2033_2042.csv")
tr = t[t.case == "CRR"]; tp = t[t.case == "CRP"]; tc = t[t.case == "CR"]
# C07 pricing is reflected in contract interest only when switched on
add("C07", "Quote reaches the contract interest only with PRICE ON: invoiced loan rate stays 0.0061 in CR0/CRR; above 0.0061 only after a quoted-rate cohort in CRP",
    "PASS" if bool((t[t.case.isin(["CR0", "CRR"])].contract_rate_invoiced.round(6) == 0.0061).all()) and float(tp.contract_rate_invoiced.max()) > 0.0061 and bool((tp[tp.year <= 2036].contract_rate_invoiced.round(6) == 0.0061).all()) else "FAIL",
    f"CRP invoiced rate max {tp.contract_rate_invoiced.max():.4f}; first above-booked year {int(tp[tp.contract_rate_invoiced.round(6) > 0.0061].year.min())}")
# C08 quote formula
q = tp[["year", "quote", "el_annual"]]
ok = bool((((q.quote - (0.0056 + q.el_annual + 0.0004)).abs() < 1e-12) | (q.quote == 0.0061)).all())
add("C08", "Quote = max(booked 0.0061, deposit 0.0056 + expected loss + margin 0.0004) in every traced year", "PASS" if ok else "FAIL", f"{len(q)} years")
# C09 no look-ahead: first traced year with arrears status is not before the first year with arrears observed
first_arr = int(t[(t.case == "CRP") & (t.arrears_close > 1e-9)].year.min())
first_stat = int(tp[tp.risk_status != "NO_ARREARS_OBSERVED"].year.min())
add("C09", "No look-ahead: the risk status changes the year AFTER the first arrears appear, never in the same year", "PASS" if first_stat == first_arr + 1 else "FAIL", f"first arrears {first_arr}; first non-trivial risk status {first_stat}")
# C10 history kept when lending stops
add("C10", "History is kept while lending stops: p_cum stays >0.1% in 2039-2041 (no mechanical reset) and status is CURE_OBSERVED", "PASS" if bool((tp[tp.year.between(2039, 2041)].p_cum > 0.1).all()) and bool((tp[tp.year.between(2039, 2041)].risk_status == "CURE_OBSERVED").all()) else "FAIL", "p_cum " + ",".join(f"{v:.3f}" for v in tp[tp.year.between(2039, 2041)].p_cum))
# C11 hurdle
dec = tc[tc.firm_declined == 1]
okh = bool(((dec.firm_return_rho < dec.quote) | (dec.firm_return_rho < 0)).all()) and bool((dec.demand_to_bank == 0).all())
add("C11", "Firm hurdle: every decline has return on capital < quote, demand to the bank is then zero; no decline without basis", "PASS" if okh else "FAIL", "declined years " + ",".join(str(int(y)) for y in dec.year))
# C12 interest ledger
il = rd("Interest_Ledger.csv"); il = il[il.case.isin(["CR0", "CRP", "CR"])]
add("C12", "Interest ledger: cash paid never exceeds accrued interest (no double booking, unpaid stays in arrears)", "PASS" if float(il.max_cash_minus_accrued.max()) <= 1e-8 else "FAIL", f"max cash-accrued {il.max_cash_minus_accrued.max():.1e}")
nm = rd("Numeric_CRR_vs_B.csv"); real = nm[~nm.file.isin(["Credit_Choice.csv", "Underwriting_Candidates.csv"])]
add("C13", "CRR vs previous B: real-economy and fund-flow files identical (<=1e-9); only the bank's evaluation columns (score, profit_annual, exp_loss) differ", "PASS" if bool((real["numeric_columns_over_1e-9"] == 0).all()) else "FAIL", f"{len(real)} files compared; evaluation-file max diff {nm[nm.file=='Credit_Choice.csv'].max_abs_diff.iloc[0]:.3f}")
patch = open(os.path.join(here, "native_overlay", "Overlay.patch"), encoding="utf-8").read()
touched = [l for l in patch.splitlines() if l[:1] in "+-" and re.search(r"1e-8|1800|TOL|CASH_TOL|PRICE_TOL", l)]
add("C14", "Overlay does not touch tolerances (1e-8, 1e-12) or the 1800 iteration ceiling", "PASS" if not touched else "FAIL", f"{len(touched)} matching changed lines")
cs = rd("Case_Summary.csv"); get = lambda c, y, col: float(cs[(cs.case == c) & (cs.year.astype(str) == str(y))][col].iloc[0])
add("C15", "Real GDP differences against CR0 (2036 / 2037 / 2055): CRR, CRP, CR", "INFO", "; ".join(f"{c} " + "/".join(f"{get(c,y,'real_gdp')-get('CR0',y,'real_gdp'):.2f}" for y in (2036, 2037, 2055)) for c in ("CRR", "CRP", "CR")))
add("C16", "Risk-only (CRR) equals previous B in decisions; the whole CR differs from CRR through the quote and the firm's hurdle (2037-2038 declined although the 2037 quote returned to 0.0061, because the opening return on capital was negative)", "INFO", "see Report")
add("C17", "Uncalibrated assumptions: arrears treated as default proxy; cure observed net; LGD 0.5; horizon 5; margin 0.0004; firm return = os_nfc/capital (scope not identified, ARTIFICIAL)", "INFO", "not adopted")
add("C18", "F cash 15 2051 limited STOP: native F run not executed", "INFO", "not run")
with open(outf, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "description", "status", "detail"]); w.writerows(rows)
for r in rows: print(r[0], r[2], r[3])
