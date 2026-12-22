"""usage: checks.py <inputs_dir> <results_dir> <out_csv>.  PASS/INFO/FAIL; tolerances pre-declared, never loosened."""
import sys, os, csv, subprocess, tempfile, hashlib, re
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
chk("C02", "hand-vector tests", t.returncode == 0, t.stdout.strip())
I = R("Identities.csv"); TOL = 1e-9
chk("C03", "real_gdp == capacity in all 24 comparable series (max abs gap)", max(fl(r["max_gdp_minus_capacity"]) for r in I) <= TOL, f"max={max(fl(r['max_gdp_minus_capacity']) for r in I):.3e} tol {TOL}")
chk("C04", "branch column blank in all comparable series (branch not recorded)", all(r["branch_values"] == "BLANK" for r in I), "|".join(sorted({r["branch_values"] for r in I})), info=True)
chk("C05", "capital roll K_close = K_open*(1-dep)+formation", max(fl(r["max_capital_roll_residual"]) for r in I) <= TOL, f"max={max(fl(r['max_capital_roll_residual']) for r in I):.3e}")
chk("C06", "K_close[t] = K_open[t+1]", max(fl(r["max_capital_link_residual"]) for r in I) <= TOL, f"max={max(fl(r['max_capital_link_residual']) for r in I):.3e}")
chk("C07", "depreciation_real = 0.0779... x K_open", max(fl(r["max_depreciation_residual"]) for r in I) <= TOL, f"max={max(fl(r['max_depreciation_residual']) for r in I):.3e}")
L = R("Labor_Common_Check.csv"); mL = max(fl(r["max_abs_dev_implied_labor_vs_FR_SQ_ANCHOR"]) for r in L)
chk("C08", "implied labor x skill identical across 24 series (N3/F labor path has no GDP effect)", mL <= 1e-12, f"max dev={mL:.3e}")
P = R("Pair_Decomposition_Annual.csv")
chk("C09", "log decomposition leaves no other/demand term", max(abs(fl(r["other_term"])) for r in P) <= 1e-12, f"max={max(abs(fl(r['other_term'])) for r in P):.3e}")
chk("C10", "dK_open reconstructed from formation differences", max(abs(fl(r["dK_unexplained"])) for r in P) <= 1e-9, f"max={max(abs(fl(r['dK_unexplained'])) for r in P):.3e}")
chk("C11", "level identity dY = supply+demand+interaction; demand/interaction = 0", max(abs(fl(r["dY"]) - fl(r["supply_level"]) - fl(r["demand_level"]) - fl(r["interaction_level"])) for r in P) <= 1e-9 and max(abs(fl(r["demand_level"])) for r in P) <= 1e-9,
    f"max demand={max(abs(fl(r['demand_level'])) for r in P):.3e}")
E_ = R("Effects_Consistency.csv"); mE = max(fl(r["abs_diff"]) for r in E_ if r["abs_diff"])
chk("C12", "Work Effects_2055 reproduced from Annual.csv differences", mE <= 1e-9, f"{len(E_)} cells max={mE:.3e}")
A = R("Absence_Evidence.csv")
chk("C13", "no fiscal token in Growth.py (capacity function module)", all(int(r["fiscal_tokens"]) == 0 for r in A), "; ".join(f"{r['evidence_lines']}:{r['fiscal_tokens']}" for r in A))
ne = open(C.path(inp, "wn", "Native_Entry.py"), encoding="utf-8").read()
chk("C14", "patched constants in Native_Entry.py equal constants used (K0 2.8387741187228124, dep 0.07790225103535901)", "2.8387741187228124" in ne and "0.07790225103535901" in ne, "found")
D = R("Demand_Margin_Ledger.csv")
chk("C15", "latent demand not recorded for FR series (margin unidentified = None)", all(r["status"].startswith("UNIDENTIFIED") for r in D), f"{sum(r['status'].startswith('UNIDENTIFIED') for r in D)}/{len(D)} series", info=True)
B = R("Debt_Bridge_Memo.csv"); chk("C16", "debt bridge candidate relation residual (not plugged)", True, "; ".join(f"{r['series']}:{float(r['max_abs_residual']):.2f}" for r in B), info=True)
V = R("F_Hypothesis_Verdict.csv"); chk("C17", "F hypothesis verdict recorded", all(r["verdict"] in ("FALSIFIED", "NOT_FALSIFIED") for r in V), "; ".join(f"{r['condition']}:{r['verdict']}" for r in V), info=True)
G = [l for l in open(C.path(inp, "wg", "Growth.py"), encoding="utf-8").read().split("\n")]
chk("C18", "capacity formula at Growth.py l.38-40", "INITIAL_OUTPUT * self.technology * disruption" in G[37] and "CAPITAL_ELASTICITY" in G[38] and "labor_index" in G[39], "l.38-40 matched")
with tempfile.TemporaryDirectory() as td:
    subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "analyze.py"), inp, td], check=True, capture_output=True)
    same = all(open(os.path.join(td, f), "rb").read() == open(os.path.join(res, f), "rb").read() for f in sorted(os.listdir(td)))
    chk("C19", "analyze.py rerun is byte-identical", same and set(os.listdir(td)) <= set(os.listdir(res)), f"{len(os.listdir(td))} files")
chk("C20", "no native re-run, no recomputation of the 83 series", True, "analysis reads fixed Annual/Fiscal_Annual/Effects only", info=True)
with open(outc, "w", newline="", encoding="utf-8") as f:
    wr = csv.DictWriter(f, fieldnames=["id", "check", "result", "detail"], lineterminator="\n"); wr.writeheader(); wr.writerows(rows)
print({k: sum(r["result"] == k for r in rows) for k in ("PASS", "INFO", "FAIL")})
