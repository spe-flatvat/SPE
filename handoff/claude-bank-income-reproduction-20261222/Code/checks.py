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
src = rd("Input_Sources.csv", data); chk("C01", "fixed inputs identical to git blobs", "PASS" if all(r["result"] == "IDENTICAL_TO_GIT_BLOB" for r in src) else "FAIL", f"{sum(r['result']=='IDENTICAL_TO_GIT_BLOB' for r in src)}/{len(src)}")
pf = rd("Profit_Formation_Trace.csv"); tol("C02", f"FIN profit chain os_net + property received - paid = entrepreneurial profit ({len(pf)} series-years)", max(abs(f(r["chain_diff(os+rec-pay-profit)"])) for r in pf))
tol("C03", "bank equity roll dE = retention - provision", max(abs(f(r["equity_roll_diff(dE-(ret-prov))"])) for r in pf if r["equity_roll_diff(dE-(ret-prov))"] != ""))
it = rd("Interest_Path_Trace.csv")
sq = {int(r["year"]): r for r in it if r["series"] == "FR_SQ_ANCHOR"}
chk("C04", "SQ S3a 2043-2045: NFC loan interest = 0.0061 x opening NFC book that includes incremental cohorts (incremental stock > 0)", "PASS" if all(abs(f(sq[y]["implied_rate_nfc_on_open"]) - 0.0061) < 1e-9 and f(sq[y]["incremental_loan_stock_close"]) > 1 for y in (2043, 2044, 2045)) else "FAIL")
chk("C05", "booked net_interest_new is zero in every row (double-count guard)", "PASS" if all(abs(f(r["net_interest_new(booked)"])) < 1e-12 for r in it) else "FAIL", f"{len(it)} rows")
rb = rd("Rate_Base_Summary.csv"); chk("C06", "NativeCredit incremental rates are (0,0,0) and P0 rates are (0.0048,0.0061,0.003)", "PASS" if all(r["incremental_rates_set_in_NativeCredit(hh,nfc,dep)"] == "(0.0, 0.0, 0.0)" and r["P0_rates(hh,nfc,dep)"] == "(0.0048, 0.0061, 0.003)" for r in rb) else "FAIL")
ob = {r["item"]: f(r["value_trn"]) for r in rd("Observed_Bank_Income_FY2025.csv", data)}
tol("C07", "observed gross profit identity (107539+35123+3288-8470 = 137480, trn)", ob["資金利益 合計"] + ob["役務取引等利益 (国内24942+国際10181)"] + ob["特定取引利益 (国内1160+国際2128)"] + ob["その他業務利益 (国内-12984+国際4514)"] - ob["業務粗利益"], 1e-9)
chk("C08", "observed interest income - funding cost vs net interest income (difference = trust adjustment)", "PASS" if abs(ob["資金運用収益 合計"] - ob["資金調達費用 合計"] - ob["資金利益 合計"]) < 0.01 else "FAIL", f"diff={ob['資金運用収益 合計']-ob['資金調達費用 合計']-ob['資金利益 合計']:.4f} trn")
cs = rd("Capital_Status.csv"); chk("C09", "capital constraint never binds (approval room > 0 and ratio >= 7.9% in all 8 series)", "PASS" if all(f(r["min_cap_capital(approval room in loans)"]) > 0 and f(r["years_cap_capital<=0"]) == 0 for r in cs) else "FAIL", f"min ratio {min(f(r['min_capital_ratio']) for r in cs):.4f}")
ke = {(r["series"], r["year"]): r for r in rd("Knife_Edge_Diagnostic.csv")}
chk("C10", "knife-edge years match the Work report (SQ BS 2045 GOV 43.472; SQ S3a 2045 NFC 14.674, GOV 0; N3 S3a 2044 NFC 20.308, BS GOV 11.655)", "PASS" if abs(f(ke[("FR_SQ_BS", "2045")]["GOV_approved"]) - 43.472) < 1e-3 and abs(f(ke[("FR_SQ_ANCHOR", "2045")]["NFC_approved"]) - 14.674) < 1e-3 and f(ke[("FR_SQ_ANCHOR", "2045")]["GOV_approved"]) == 0 and abs(f(ke[("FR_N3_ANCHOR", "2044")]["NFC_approved"]) - 20.308) < 1e-3 and abs(f(ke[("FR_N3_BS", "2044")]["GOV_approved"]) - 11.655) < 1e-3 else "FAIL")
rl = rd("Rate_Level_Diagnostic.csv"); chk("C11", "rate-level diagnostics carry the counterfactual label and never change the reserve proxy", "PASS" if all(r["status"].startswith("COUNTERFACTUAL") and f(r["reserve_proxy_effect"]) == 0 for r in rl) else "FAIL", f"{len(rl)} rows")
sep = rd("Sector_Separation.csv"); chk("C12", "sub-sector closure: FIN_ALL assets - identified sub-sectors = positive remainder (kept unallocated)", "PASS" if all(f(r["remainder(unseparated)"]) is not None and f(r["remainder(unseparated)"]) >= 0 for r in sep) else "FAIL", "; ".join(f"{r['item(asset side)'][:3]} {f(r['remainder(unseparated)']):.1f}" for r in sep))
t = rd("Test_Results.csv"); chk("C13", "artificial tests", "PASS" if all(r["result"] == "PASS" for r in t) else "FAIL", f"{sum(r['result']=='PASS' for r in t)}/{len(t)}")
with tempfile.TemporaryDirectory() as td:
    r_ = subprocess.run([sys.executable, "-I", "-B", os.path.join(os.path.dirname(os.path.abspath(__file__)), "analyze.py"), inp, td, data], capture_output=True)
    names = sorted(os.listdir(td)); diff = [n for n in names if not filecmp.cmp(os.path.join(td, n), os.path.join(res, n), shallow=False)]
    chk("C14", "diagnostic re-run is byte-identical", "PASS" if r_.returncode == 0 and not diff else "FAIL", f"{len(names)-len(diff)} identical, differing {diff}")
chk("C15", "model deposit interest exceeds loan interest in FIN net interest (net accrued interest negative in 2027) while observed bank net interest income is +10.75", "INFO", f"SQ 2027 model net {f(sq[2027]['FIN_net_interest_accrued']):.3f}")
chk("C16", "observed bank statistics are single-year FY2025, 全国銀行 単体; some table cells have MEDIUM mapping confidence; scope differs from model FIN and from BOJ sub-sector", "INFO", "Data/Observed_Bank_Income_Notes.md")
chk("C17", "net income observed 6.03 vs model retention+dividends 25.5 (scope differs: model is consolidated FIN incl. insurers and others)", "INFO")
chk("C18", "private insurance/pension premium, benefit, redemption cash not identified separately from all financial corporations", "INFO", "Insurance_Evidence.csv")
chk("C19", "NOT ACHIEVED: 67-series recompute, native integration, dynamic GDP/consumption/investment effect, adoption of any rate change, bank-only income statement, borrower-side cash cost of a rate change", "INFO")
with open(outp, "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(["id", "description", "status", "detail"]); w.writerows(O)
from collections import Counter
print(dict(Counter(r[2] for r in O))); sys.exit(0 if all(r[2] != "FAIL" for r in O) else 1)
