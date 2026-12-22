"""usage: checks.py <inputs_dir> <results_dir> <out_csv>. PASS/INFO/FAIL; tolerances pre-declared (1e-8 for Work-printed identities, 1e-12 for pure arithmetic); never loosened."""
import sys, os, csv, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import common as C
inp, res, outc = sys.argv[1:4]
R = lambda f: list(csv.DictReader(open(os.path.join(res, f), encoding="utf-8")))
fl = lambda x: float(x) if x not in ("", None) else None
rows = []
def chk(i, name, ok, detail, info=False): rows.append(dict(id=i, check=name, result=("INFO" if info else ("PASS" if ok else "FAIL")), detail=detail))
src = list(csv.DictReader(open(os.path.join(os.path.dirname(HERE), "Data", "Input_Sources.csv"), encoding="utf-8")))
chk("C01", "fixed inputs byte-identical to git blobs", all(r["result"] == "IDENTICAL_TO_GIT_BLOB" for r in src), f"{sum(r['result']=='IDENTICAL_TO_GIT_BLOB' for r in src)}/{len(src)}")
t = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "tests.py")], capture_output=True, text=True)
chk("C02", "hand-vector tests (fixed before first run)", t.returncode == 0, t.stdout.strip())
F = R("Firm_Funds_Chain.csv")
chk("C03", "cash_before_credit = max(0, operating cash - principal) in all 5 traced years", max(abs(fl(r["identity_residual"])) for r in F) <= 1e-8, f"max={max(abs(fl(r['identity_residual'])) for r in F):.3e} (tol 1e-8)")
chk("C04", "investment budget = cash_before_credit + legacy room + approved credit", max(abs(fl(r["budget_residual"])) for r in F) <= 1e-8, f"max={max(abs(fl(r['budget_residual'])) for r in F):.3e}")
chk("C05", "existing-rule waterfall reproduces the Work budget (OFF regression)", max(abs(fl(r["waterfall_residual"])) for r in F) <= 1e-8, f"max={max(abs(fl(r['waterfall_residual'])) for r in F):.3e}")
Q = R("Credit_Screen_Reproduction.csv")
chk("C06", "credit screen: approved = min(demand, cap_liquidity, cap_capital); 2041 binding = liquidity", max(abs(fl(r["approved_reported"]) - fl(r["approved_recomputed"])) for r in Q) <= 1e-8 and [r for r in Q if r["year"] == "2041"][0]["binding_recomputed"] == "liquidity", f"max={max(abs(fl(r['approved_reported']) - fl(r['approved_recomputed'])) for r in Q):.3e}")
S = R("Sufficiency_Test_2041.csv")
chk("C07", "no observed operating-cash level (2039-2043, 2041 reported) covers principal + request base without credit", all(r["covers_need"] == "False" for r in S), f"need={fl(S[0]['needed_for_full_internal_investment']):.2f}; max op={max(fl(r['operating_cash']) for r in S):.2f}")
E_ = R("Event_Scan.csv"); e7 = [r for r in E_ if r["threshold"] == "0.7"]
chk("C08", "y/y < 0.7 events: capital-scope ON-1 series vs others", True, "ON-1: " + ", ".join(sorted({r['series'] + '@' + r['year'] for r in e7 if r['family'] == 'capital-scope ON-1'})) + "; ON-2: " + str(sum(r['family'] == 'capital-scope ON-2' for r in e7)) + "; legacy/other: " + ", ".join(sorted({r['series'] + '@' + r['year'] for r in e7 if r['family'] == 'legacy/other'})), info=True)
sp = {r["item"]: fl(r["value"]) for r in R("Avail_Change_Split_2040_2041.csv")}
chk("C09", "2040->2041 change in (operating cash - principal): principal share", True, f"principal {sp['share of unclipped change from principal']:.3f}, operating cash {sp['share from operating cash']:.3f}", info=True)
cc = [r for r in R("Condition_Comparison.csv") if r["policy"] == "N3置換100%" and 2035 <= int(r["year"]) <= 2041]
chk("C10", "ON-1 / R0 depreciation ratio (N3 replacement 100%, 2035-2041)", True, f"{min(fl(r['ON1_over_R0_depreciation']) for r in cc):.3f}-{max(fl(r['ON1_over_R0_depreciation']) for r in cc):.3f}", info=True)
chk("C11", "implied bank free liquidity at screen (2039/2040/2041)", True, "/".join(f"{fl(r['bank_free_liquidity_implied']):.4g}" for r in F[:3]), info=True)
wk = R("Results/Checks.csv") if False else list(csv.DictReader(open(C.path(inp, "wk", "Results/Checks.csv"), encoding="utf-8")))
chk("C12", "Work Checks.csv: all printed checks passed", all(r["passed"] == "True" for r in wk), f"{sum(r['passed']=='True' for r in wk)}/{len(wk)}")
with tempfile.TemporaryDirectory() as td:
    subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "analyze.py"), inp, td], check=True, capture_output=True)
    same = all(open(os.path.join(td, f), "rb").read() == open(os.path.join(res, f), "rb").read() for f in sorted(os.listdir(td)))
    chk("C13", "analyze.py rerun is byte-identical", same, f"{len(os.listdir(td))} files")
chk("C14", "no native re-run, no 95-series recomputation, no rule/coefficient change; counterfactual rows are diagnostic arithmetic", True, "fixed outputs only", info=True)
with open(outc, "w", newline="", encoding="utf-8") as f:
    wr = csv.DictWriter(f, fieldnames=["id", "check", "result", "detail"], lineterminator="\n"); wr.writeheader(); wr.writerows(rows)
print({k: sum(r["result"] == k for r in rows) for k in ("PASS", "INFO", "FAIL")})
for r in rows:
    if r["result"] == "FAIL": print(r)
