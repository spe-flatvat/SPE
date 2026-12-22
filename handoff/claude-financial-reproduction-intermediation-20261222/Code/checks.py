"""Checks.  usage: checks.py <inputs_dir> <results_dir> <data_dir> <out_csv>"""
import sys, os, csv, subprocess, tempfile, filecmp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
inp, res, data, outp = sys.argv[1:5]
rd = lambda n, d=res: list(csv.DictReader(open(os.path.join(d, n), encoding="utf-8")))
f = lambda x: float(x) if x not in ("", None) else None
O = []
def chk(c, d, s, det=""): O.append([c, d, s, det])
def tol(c, d, v, t=1e-8): chk(c, d, "PASS" if abs(v) <= t else "FAIL", f"value={v:.3e} tol={t:.0e}")
mx = lambda n, k: max(abs(f(r[k])) for r in rd(n) if r[k] not in ("", None))
src = rd("Input_Sources.csv", data); chk("C01", "fixed inputs identical to git blobs", "PASS" if all(r["result"] == "IDENTICAL_TO_GIT_BLOB" for r in src) else "FAIL", f"{sum(r['result']=='IDENTICAL_TO_GIT_BLOB' for r in src)}/{len(src)}")
tol("C02", "free liquidity formula reproduces booked signed_liquidity_at_screen (240 series-years)", mx("Free_Liquidity_Reproduction.csv", "diff"))
cs = rd("Candidate_Sequence_Reproduction.csv"); tol("C03", f"sequential candidate rule reproduces booked approvals ({len(cs)} candidates)", mx("Candidate_Sequence_Reproduction.csv", "diff"))
chk("C04", "reasons reproduced (BELOW_HURDLE rows are the Work's profitability screen taken as booked)", "PASS" if all(r["booked_reason"] == "BELOW_HURDLE" or r["booked_reason"] == r["reproduced_reason"] for r in cs) else "FAIL", f"{sum(r['booked_reason']!='BELOW_HURDLE' and r['booked_reason']==r['reproduced_reason'] for r in cs)} matched; {sum(r['booked_reason']=='BELOW_HURDLE' for r in cs)} screened out")
tol("C05", "free-before-candidates bridge: R_open + cash flow - enc - L x (D_open + legacy - repayment collected)", mx("Liquidity_Recovery_Bridge.csv", "diff"))
tol("C06", "reserve roll identity", mx("Bank_Roll_Audit.csv", "reserve_roll_diff")); tol("C07", "deposit roll identity", mx("Bank_Roll_Audit.csv", "deposit_roll_diff"))
tol("C08", "equity roll: dE = retention - provision", mx("Bank_Roll_Audit.csv", "equity_roll_diff(dE-(retention-provision))"))
au = rd("Bank_Roll_Audit.csv"); chk("C09", "opening = prior close for reserves, deposits, equity, bonds", "PASS" if all(r[k] in ("", "True") for r in au for k in ("cont_reserves", "cont_deposits", "cont_equity", "cont_bonds")) else "FAIL", f"{sum(r['cont_reserves']=='True' for r in au)} transitions")
ia = rd("Insurance_Pool_Audit.csv")
tol("C10", "custody roll: close = open + coupon - purchase", mx("Insurance_Pool_Audit.csv", "roll_diff(open+coupon-purchase-close)"))
tol("C11", "investable = custody - floor - benefit_diag", mx("Insurance_Pool_Audit.csv", "investable_diff(custody-floor-benefit_diag)"))
chk("C12", "purchase never exceeds min(investable, willing)", "PASS" if all(f(r["unused_capacity(min(inv,willing)-purchase)"]) > -1e-9 for r in ia if r["unused_capacity(min(inv,willing)-purchase)"] != "") else "FAIL")
tol("C13", "custody continuity (open = prior close)", max(abs(f(r["continuity_diff"])) for r in ia if r["continuity_diff"] != ""))
pr = rd("Prohibitions_Check.csv"); chk("C14", "BOJ automatic underwriting and new reserves are zero in every row", "PASS" if all(f(r["max_abs"]) == 0 for r in pr) else "FAIL", str([(r["item"], r["rows"]) for r in pr]))
t = rd("Test_Results.csv"); chk("C15", "artificial tests", "PASS" if all(r["result"] == "PASS" for r in t) else "FAIL", f"{sum(r['result']=='PASS' for r in t)}/{len(t)}")
orow = rd("Order_Sensitivity.csv"); chk("C16", "order permutations conserve liquidity used and carry the no-funds label", "PASS" if all(r["status"] == "DIAGNOSTIC_ORDER_ONLY_NO_FUNDS_ADDED" and abs(f(r["liquidity_used"]) - min(f(r["free_liquidity"]), f(r["required_liquidity_all"]))) < 1e-9 for r in orow) else "FAIL", f"{len(orow)} rows")
sq = {r["year"]: r for r in rd("SQ_2043_2049_Anchor_vs_BS.csv")}
chk("C17", "SQ 2045 anchor: NFC loan 14.674, free liquidity at GOV 0, GOV 0 vs BS GOV 43.472 (Work report)", "PASS" if abs(f(sq["2045"]["NFC_loan_approved_A"]) - 14.673585) < 1e-5 and abs(f(sq["2045"]["GOV_approved_A"])) < 1e-12 and abs(f(sq["2045"]["GOV_approved_BS"]) - 43.47208) < 1e-4 else "FAIL")
chk("C18", "SQ 2047 insurer purchase 1.185 vs 12.317 (Work report)", "PASS" if abs(f(sq["2047"]["ins_purchase_A"]) - 1.18503) < 1e-4 and abs(f(sq["2047"]["ins_purchase_BS"]) - 12.3166) < 1e-3 else "FAIL")
with tempfile.TemporaryDirectory() as td:
    r_ = subprocess.run([sys.executable, "-I", "-B", os.path.join(os.path.dirname(os.path.abspath(__file__)), "analyze.py"), inp, td], capture_output=True)
    names = sorted(os.listdir(td)); diff = [n for n in names if not filecmp.cmp(os.path.join(td, n), os.path.join(res, n), shallow=False)]
    chk("C19", "diagnostic re-run is byte-identical", "PASS" if r_.returncode == 0 and not diff else "FAIL", f"{len(names)-len(diff)} identical, differing {diff}")
nb = [f(r["net_interest_new"]) for r in rd("Bank_Roll_Audit.csv") if r["net_interest_new"] != ""]
chk("C20", "bank net_interest_new is zero in every populated bank-year (profit formation from loan/bond interest is not connected)", "INFO", f"{len(nb)} rows, max abs {max(abs(x) for x in nb):.3g}")
tol("C21", "bank_reserve_close_residual is numerically zero (no reserve plug in the fixed output)", mx("Bank_Roll_Audit.csv", "reserve_close_residual_memo"), 1e-10)
chk("C22", "premium/benefit/redemption cash columns are empty; diagnostic proxies stay out of the pool", "INFO", f"{sum(r['premium_cash_identified']=='' for r in ia)}/{len(ia)} rows without identified premium cash")
chk("C23", "observed vs model: bank securities and insurer liabilities differ in boundary/scope", "INFO", "Observed_vs_Model.csv")
chk("C24", "binding years with two or more competing positive candidates (order effect) are few", "INFO", f"{len({(r['series'],r['year']) for r in orow})} series-years")
chk("C25", "NOT ACHIEVED: 59-series recompute, native integration, dynamic causal effect, adoption, replenishment candidate for insurers (no identified cash)", "INFO")
with open(outp, "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(["id", "description", "status", "detail"]); w.writerows(O)
from collections import Counter
print(dict(Counter(r[2] for r in O))); sys.exit(0 if all(r[2] != "FAIL" for r in O) else 1)
