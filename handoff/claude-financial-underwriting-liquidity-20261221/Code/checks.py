"""Independent checks of delivered CSVs.  usage: checks.py <inputs_dir> <results_dir> <data_dir> <out_csv>"""
import sys, os, csv, re, subprocess, tempfile, filecmp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
inp, res, data, outp = sys.argv[1:5]
rd = lambda n, d=res: list(csv.DictReader(open(os.path.join(d, n), encoding="utf-8")))
f = lambda x: float(x) if x not in ("", None) else None
O = []
def chk(c, d, s, det): O.append([c, d, s, det])
def tol(c, d, v, t=1e-8, info=False): chk(c, d, "PASS" if abs(v) <= t else ("INFO" if info else "FAIL"), f"value={v:.3e} tol={t:.0e}")
src = rd("Input_Sources.csv", data); chk("C01", "fixed inputs identical to git blobs", "PASS" if all(r["result"] == "IDENTICAL_TO_GIT_BLOB" for r in src) else "FAIL", f"{sum(r['result']=='IDENTICAL_TO_GIT_BLOB' for r in src)}/{len(src)}")
L = [r for r in C.rows(inp, "wk", "Results/Fiscal_Cap_Annual.csv") if r["scope"] == "CENTRAL" and r["offer"] != ""]
tol("C02", "ledger identity settled = bank+hh+nfc+ins (290 series-years)", max(abs(f(r["settled"]) - (f(r["bank_choice_approved"]) + f(r["hh_actual"]) + f(r["nfc_actual"]) + f(r["ins_actual"]))) for r in L), 1e-8)
tol("C03", "ledger identity unabsorbed = offer - settled", max(abs(f(r["unabsorbed"]) - (f(r["offer"]) - f(r["settled"]))) for r in L), 1e-8)
tol("C04", "ledger identity unraised = above_frame + unabsorbed", max(abs(f(r["unraised"]) - (f(r["above_frame"]) + f(r["unabsorbed"]))) for r in L), 1e-8)
chk("C05", "ledger size", "PASS" if len(L) == 290 else "FAIL", f"{len(L)} rows, {len({r['series'] for r in L})} series")
chk("C06", "BOJ underwriting and reserves added are zero in every row (prohibitions kept)", "PASS" if all(abs(f(r["boj_underwriting"])) < 1e-12 and abs(f(r["reserves_added"])) < 1e-12 for r in L) else "FAIL", "")
chk("C07", "frame regime REF_FY19, ratio 0.06569993, previous backlog 0 in every row", "PASS" if {r["frame_regime"] for r in L} == {"REF_FY19"} and {round(f(r["cap_ratio"]), 9) for r in L} == {0.06569993} and {f(r["previous_backlog_input"]) for r in L} == {0.0} else "FAIL", "")
reasons = {r["bank_choice_reason"] for r in L}; chk("C08", "bank reasons observed", "INFO", str(sorted(reasons)) + " (capital never binds in the ledger)")
rr = rd("Current_Rule_Reproduction.csv")
tol("C09", "current rule reproduced: settled", max(abs(f(r["d_settled"])) for r in rr), 1e-8); tol("C10", "current rule reproduced: unabsorbed", max(abs(f(r["d_unabsorbed"])) for r in rr), 1e-8)
chk("C11", "bank reasons reproduced", "PASS" if all(r["bank_reason_booked"] == r["bank_reason_rule"] for r in rr) else "FAIL", f"{sum(r['bank_reason_booked']==r['bank_reason_rule'] for r in rr)}/{len(rr)}")
tol("C12", "bank request = offer - hh - nfc", max(abs(f(r["d_request"])) for r in rr), 1e-8)
cc = open(C.path(inp, "wbm", "Code/credit_choice.py"), encoding="utf-8").read()
m = re.search(r"K_MIN, LIQ_MIN, LEAK = ([0-9.]+), ([0-9.]+), ([0-9.]+)", cc); import fin_underwriting as U
chk("C13", "model constants equal the fixed credit_choice.py", "PASS" if m and (float(m.group(1)), float(m.group(2)), float(m.group(3))) == (U.K_MIN, U.LIQ_MIN, U.LEAK) else "FAIL", str(m.groups() if m else None))
dg = rd("Debt_Gap_Decomposition_Annual.csv"); tol("C14", "debt-gap yearly identity residual", max(abs(f(r["identity_residual"])) for r in dg), 1e-8)
sm = {(r["anchor"], r["comparator"]): r for r in rd("Debt_Gap_Summary.csv")}
s0 = sm[("SQ_ANCHOR", "SQ_BS")]; tol("C15", "SQ 2055 debt gap reproduces -41.377", f(s0["gap_2055"]) + 41.377, 6e-4)
tol("C16", "opening gap + PB + interest/other + unfunded = gap (all pairs)", max(abs(f(r["gap_2055"]) - f(r["opening_gap_2027"]) - f(r["cum_from_PB"]) - f(r["cum_from_interest_other"]) - f(r["cum_from_unfunded_need"])) for r in sm.values()), 1e-8)
chk("C17", "SQ material years and share (request: 96.4% in 2045-47)", "PASS" if s0["material_years"] == "2045,2046,2047" and abs(f(s0["share_in_material_years"]) - 0.964) < 5e-4 else "FAIL", f"{s0['material_years']} {f(s0['share_in_material_years']):.4f}")
w = {(r["anchor"], r["comparator"], r["window"]): r for r in rd("Insurance_And_Bank_Window_Totals.csv")}["SQ_ANCHOR", "SQ_BS", "2044-2048"], 
w = w[0]
tol("C19", "SQ 2044-2048: d_bank + d_ins + d_hh... : cum d_unabsorbed = -(d_bank + d_ins + d_hh_nfc) (offer equal)", f(w["diff_unabsorbed"]) + f(w["diff_bank"]) + f(w["diff_ins"]) - (sum(f(r["d_offer"]) - f(r["d_hh"]) - f(r["d_nfc"]) for r in rd("Year_Bridge_Pairs.csv") if r["anchor"] == "SQ_ANCHOR" and 2044 <= int(r["year"]) <= 2048)), 1e-8)
ins = [sum(f(r["ins_actual"]) for r in L if r["series"] == s) for s in sorted({r["series"] for r in L}) if s.startswith("SQ")]
chk("C20", "insurer cumulative purchases equal across SQ series (finite pool)", "PASS" if max(ins) - min(ins) < 0.2 else "FAIL", f"{min(ins):.3f}-{max(ins):.3f}")
tests = rd("Test_Results.csv"); chk("C21", "artificial tests", "PASS" if all(r["result"] == "PASS" for r in tests) else "FAIL", f"{sum(r['result']=='PASS' for r in tests)}/{len(tests)}")
cf = rd("Constraint_Counterfactuals.csv"); chk("C22", "every counterfactual row is labelled not actual funds", "PASS" if all(r["status"] == "COUNTERFACTUAL_DIAGNOSTIC_NOT_ACTUAL_FUNDS" for r in cf) else "FAIL", f"{len(cf)} rows")
chk("C23", "non-additivity present (both-bank-ins != 0 in binding years)", "INFO", f"{sum(abs(f(r['non_additivity(both-bank-ins)']))>1e-6 for r in cf)}/{len(cf)} rows non-additive; relaxing either constraint alone closes the whole gap when the other is binding")
with tempfile.TemporaryDirectory() as td:
    r_ = subprocess.run([sys.executable, "-I", "-B", os.path.join(os.path.dirname(os.path.abspath(__file__)), "analyze.py"), inp, td], capture_output=True)
    same = [n for n in sorted(os.listdir(td)) if filecmp.cmp(os.path.join(td, n), os.path.join(res, n), shallow=False)]; diff = [n for n in sorted(os.listdir(td)) if n not in same]
    chk("C24", "diagnostic re-run is byte-identical", "PASS" if r_.returncode == 0 and not diff else "FAIL", f"{len(same)} identical, differing: {diff}")
chk("C25", "F and N3 anchor/control underwriting columns are absent from the fixed ledger", "INFO", "debt-gap pairs for F/N3 limited to C123 vs C12 (None kept for the rest)")
chk("C26", "NOT ACHIEVED: 51-series recompute, native integration, dynamic 30-year causality, adoption of any change", "INFO", "static ledger decomposition and counterfactual arithmetic only")
with open(outp, "w", newline="", encoding="utf-8") as fh:
    w_ = csv.writer(fh, lineterminator="\n"); w_.writerow(["id", "description", "status", "detail"]); w_.writerows(O)
from collections import Counter
print(dict(Counter(r[2] for r in O))); sys.exit(0 if all(r[2] != "FAIL" for r in O) else 1)
