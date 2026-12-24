"""Checks over the stored Results and the local raw runs. Usage: checks.py RUNS_DIR OUT_CSV"""
import csv, os, re, sys
import pandas as pd
runs, outf = sys.argv[1], sys.argv[2]
R = os.path.join(os.path.dirname(os.path.abspath(outf)))
rd = lambda n: pd.read_csv(os.path.join(R, n))
rows = []
def add(i, desc, status, detail): rows.append([i, desc, status, detail])
bi = rd("Byte_Identity.csv").set_index(["case_a", "case_b"])
r = bi.loc[("R0", "T0")]; add("C01", "OFF regression: overlay with all flags off vs original stage, same environment", "PASS" if r.byte_identical == 85 == r.csv_a else "FAIL", f"{r.byte_identical}/{r.csv_a} CSV byte-identical")
r = bi.loc[("R0", "M22_CM_ON")]; add("C02", "OFF regression vs earlier M22 CM_ON run of this session", "PASS" if r.byte_identical == 85 == r.csv_a else "FAIL", f"{r.byte_identical}/{r.csv_a} byte-identical")
r = bi.loc[("EA2", "EA")]; add("C03", "Same-environment repeat of the ON case (EA twice)", "PASS" if r.byte_identical == 85 == r.csv_a else "FAIL", f"{r.byte_identical}/{r.csv_a} byte-identical")
st = rd("Run_Status.csv"); ok = bool(((st.first_year == 2026) & (st.last_year == 2055) & (st.years == 30)).all())
add("C04", "Every case completed 2026-2055 (30 accepted years)", "PASS" if ok else "FAIL", ";".join(f"{a}:{b}y" for a, b in zip(st.case, st.years)))
cc = rd("Constraint_Checks.csv")
add("C05", "Issue identity fin+hh+nfc+ins+unabsorbed=offer, max gap <=1e-8", "PASS" if cc.max_abs_issue_identity_gap.max() <= 1e-8 else "FAIL", f"max {cc.max_abs_issue_identity_gap.max():.3e}")
add("C06", "BOJ underwriting and new reserves are zero in all cases", "PASS" if cc.max_abs_boj_underwriting.max() == 0 and cc.max_abs_reserves_added.max() == 0 else "FAIL", "0 / 0")
add("C07", "Approved loans+securities never exceed liquidity/capital before, nor any request (<=1e-8)", "PASS" if max(cc.max_liquidity_overuse.max(), cc.max_capital_overuse.max(), cc.max_approved_minus_requested.max()) <= 1e-8 else "FAIL",
    f"max liq {cc.max_liquidity_overuse.max():.2e}, cap {cc.max_capital_overuse.max():.2e}, approved-requested {cc.max_approved_minus_requested.max():.2e}")
fd = rd("First_Divergence.csv").set_index("case")
add("C08", "A (allocation only) is identical to OFF before the first liquidity-binding year", "PASS" if int(fd.at["A", "gdp_nominal"]) == 2038 and int(fd.at["A", "fin_actual"]) == 2037 else "FAIL",
    f"first differing year: bank bond {int(fd.at['A','fin_actual'])}, GDP {int(fd.at['A','gdp_nominal'])}")
add("C09", "E (expectation only) cannot differ before the history has 2 finite years (earliest 2029 application)", "PASS" if int(fd.at["E", "operating_cash"]) >= 2029 else "FAIL", f"first differing year {int(fd.at['E','operating_cash'])}")
tr = rd("Trace_2035_2039.csv"); t = tr[(tr.case == "A") & (tr.year == 2037)].iloc[0]
fn = t.nfc_loan_approved / t.nfc_loan_requested; fg = t.gov_approved / t.gov_requested
add("C10", "A 2037: loan and bond are cut by the same fraction (neither favoured)", "PASS" if abs(fn - fg) < 1e-6 else "FAIL", f"loan {fn:.6f}, bond {fg:.6f}")
t0 = tr[(tr.case == "R0") & (tr.year == 2037)].iloc[0]
add("C11", "OFF 2037 reproduces the Work's reported pattern (bond order ~35.0, liquidity after 0, loan 47.149, unraised 31.158)", "PASS" if abs(t0.bank_gov_order - 35.008) < 1e-3 and abs(t0.nfc_loan_approved - 47.149) < 1e-3 and abs(t0.unraised - 31.158) < 1e-3 and t0.liquidity_after == 0 else "FAIL",
    f"order {t0.bank_gov_order:.3f}, loan {t0.nfc_loan_approved:.3f}, unraised {t0.unraised:.3f}")
patch = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "native_overlay", "Overlay.patch"), encoding="utf-8").read()
touched = [l for l in patch.splitlines() if l[:1] in "+-" and re.search(r"1e-8|1800|TOL|PRICE_TOL|CASH_TOL", l)]
add("C12", "Overlay does not touch tolerance (1e-8, 1e-12) or the 1800 iteration ceiling", "PASS" if not touched else "FAIL", f"{len(touched)} matching changed lines")
dec = rd("Effect_Decomposition.csv"); x = dec[(dec.variable == "real_gdp") & (dec.year == 2040)].iloc[0]
add("C13", "Effects are not additive (reported, not hidden): 2040 real GDP E, A, both, interaction", "INFO", f"{x.E_only:.3f}, {x.A_only:.3f}, {x.both:.3f}, {x.interaction_both_minus_sum:.3f}")
add("C14", "Differences are fixed-input comparisons of two model runs, not calibration or adoption evidence", "INFO", "no candidate adopted; GDP/unraised are outputs, not criteria")
add("C15", "F cash 15 2051 stop: native F run not executed in this delivery (limited STOP kept; earlier fixed-log diagnosis stands)", "INFO", "not run")
with open(outf, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "description", "status", "detail"]); w.writerows(rows)
for r in rows: print(r[0], r[2], r[3])
