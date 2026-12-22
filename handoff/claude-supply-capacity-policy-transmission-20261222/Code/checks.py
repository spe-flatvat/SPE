"""usage: checks.py <inputs_dir> <results_dir> <out_csv>. PASS/INFO/FAIL, tolerances pre-declared (1e-9 / 1e-12), never loosened."""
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
K = R("Capacity_Reconciliation.csv")
chk("C03", "real_gdp == capacity (R0 + FR, 8 series)", max(abs(fl(r["real_minus_capacity"])) for r in K) <= 1e-9, f"{len(K)} rows max={max(abs(fl(r['real_minus_capacity'])) for r in K):.3e}")
chk("C04", "implied skill factor == 1 (labor = demography L_ratio) in all rows", max(abs(fl(r["implied_skill_factor"]) - 1.) for r in K) <= 1e-12, f"max dev={max(abs(fl(r['implied_skill_factor']) - 1.) for r in K):.3e}")
S = R("Capital_Scope_Rederivation.csv")
chk("C05", "capital path re-derived from formation flows equals reported K_open", max(abs(fl(r["K_run_reported"]) - fl(r["K_run_rederived"])) for r in S) <= 1e-9, f"max={max(abs(fl(r['K_run_reported']) - fl(r['K_run_rederived'])) for r in S):.3e}")
D = R("Demand_Excess_Diagnostic.csv")
chk("C06", "demand_excess recomputed = reported; all R0 years supply bound; real=capacity", len(D) == 116 and all(abs(fl(r["demand_excess_reported"]) - fl(r["demand_excess_recomputed"])) <= 1e-9 and r["supply_bound"] == "True" and r["real_gdp_equals_capacity"] == "True" for r in D),
    f"{len(D)} rows; excess range {min(fl(r['demand_excess_recomputed']) for r in D):.2f}-{max(fl(r['demand_excess_recomputed']) for r in D):.2f}")
F = R("Capital_Formation_Split.csv")
chk("C07", "formation = replacement+expansion ; depreciation = replacement+shortfall", max(max(abs(fl(r["formation_real"]) - fl(r["replacement"]) - fl(r["expansion"])), abs(fl(r["depreciation_real"]) - fl(r["replacement"]) - fl(r["shortfall"]))) for r in F) <= 1e-9, f"{len(F)} rows")
P = R("Policy_Supply_Differences_R0.csv")
chk("C08", "policy dlnY equals capital term (labor/skill/tech common)", max(abs(fl(r["dlnY"]) - fl(r["dlnK_term"])) for r in P) <= 1e-12, f"max={max(abs(fl(r['dlnY']) - fl(r['dlnK_term'])) for r in P):.3e}")
A = R("Absence_Evidence.csv"); chk("C09", "no pension/public/housing/fiscal variable in Growth.py; none in labor construction", all(int(r["tokens"]) == 0 for r in A), "; ".join(f"{r['tokens']}" for r in A))
ne = open(C.path(inp, "ne", "Native_Entry.py"), encoding="utf-8").read()
chk("C10", "Native_Entry patch constants equal non-housing case constants", "2.8387741187228124" in ne and "0.07790225103535901" in ne, "found")
ev = R("Evidence.csv"); chk("C11", "SNA FY2024 GFCF/CFC rows for 6 sectors present", sum(1 for r in ev if r["id"].endswith("-ratio")) == 6, f"{sum(1 for r in ev if r['id'].endswith('-ratio'))} ratios")
s55 = [r for r in S if r["year"] == "2055" and r["series"] == "BI_R0_SQ_ANCHOR"][0]
chk("C12", "capital-scope sensitivity 2055 (SQ): all-assets / flow-only proxy dlnC", True, f"{fl(s55['dlnC_all_vs_run']):.4f} / {fl(s55['dlnC_flowonly_vs_run']):.4f}", info=True)
L = R("Labor_Supply_Bound.csv"); l55 = [r for r in L if r["year"] == "2055"][0]
chk("C13", "labor upper-bound (65-74 rate -> 60-64 rate), 2055 dlnL / dlnCapacity (NOT a policy effect)", True, f"{fl(l55['bound_dlnL_65_74']):.4f} / {fl(l55['bound_dlnCapacity_65_74']):.4f}", info=True)
chk("C14", "demand-excess components unidentified (None)", all(r["excess_components_unrealised_C_I"] == "" for r in D), "RAT_unrealised_* not exported", info=True)
with tempfile.TemporaryDirectory() as td:
    subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "analyze.py"), inp, td], check=True, capture_output=True)
    same = all(open(os.path.join(td, f), "rb").read() == open(os.path.join(res, f), "rb").read() for f in sorted(os.listdir(td)))
    chk("C15", "analyze.py rerun is byte-identical", same, f"{len(os.listdir(td))} files")
chk("C16", "no native re-run, no 87-series recomputation, no coefficient change", True, "fixed outputs only", info=True)
with open(outc, "w", newline="", encoding="utf-8") as f:
    wr = csv.DictWriter(f, fieldnames=["id", "check", "result", "detail"], lineterminator="\n"); wr.writeheader(); wr.writerows(rows)
print({k: sum(r["result"] == k for r in rows) for k in ("PASS", "INFO", "FAIL")})
for r in rows:
    if r["result"] == "FAIL": print(r)
