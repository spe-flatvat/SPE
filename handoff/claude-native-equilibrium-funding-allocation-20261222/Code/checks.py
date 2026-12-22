"""usage: checks.py <inputs_dir> <results_dir> <out_csv>. Tolerances pre-declared: Work-printed identities 1e-8, pure arithmetic 1e-12; never loosened."""
import sys, os, csv, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import common as C
inp, res, outc = sys.argv[1:4]
R = lambda f: list(csv.DictReader(open(os.path.join(res, f), encoding="utf-8"))); fl = lambda x: float(x) if x not in ("", None) else None
rows = []
def chk(i, name, ok, detail, info=False): rows.append(dict(id=i, check=name, result=("INFO" if info else ("PASS" if ok else "FAIL")), detail=detail))
src = list(csv.DictReader(open(os.path.join(os.path.dirname(HERE), "Data", "Input_Sources.csv"), encoding="utf-8")))
chk("C01", "fixed inputs byte-identical to git blobs", all(r["result"] == "IDENTICAL_TO_GIT_BLOB" for r in src), f"{sum(r['result']=='IDENTICAL_TO_GIT_BLOB' for r in src)}/{len(src)}")
t = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "tests.py")], capture_output=True, text=True); chk("C02", "hand-vector tests (fixed before first run)", t.returncode == 0, t.stdout.strip())
S = {r["case"]: r for r in R("Fixed_Point_Summary.csv")}
chk("C03", "all three cases stop at residual <= 1e-8 (self-reported stop condition re-read)", all(fl(r["max_abs_target_minus_guess"]) <= 1e-8 for r in S.values()), "max=" + format(max(fl(r["max_abs_target_minus_guess"]) for r in S.values()), ".3e"))
chk("C04", "2041 outcomes reproduce Work report (GDP 433.763381/458.921893/433.770208)", all(abs(fl(S[k]["real_gdp"]) - v) < 5e-7 for k, v in (("EXISTING", 433.763381), ("LOW_SEED", 458.921893), ("LOW_DAMPING", 433.770208))), "|diff|<5e-7")
chk("C05", "iteration counts 95/73/111", [int(S[k]["iterations"]) for k in ("EXISTING", "LOW_SEED", "LOW_DAMPING")] == [95, 73, 111], "95/73/111")
FA = {r["case"]: r for r in R("Funds_Allocation_2041.csv")}
chk("C06", "EXISTING rule reproduces observed investment budget in all 3 cases", max(abs(fl(r["existing_residual"])) for r in FA.values()) <= 1e-8, "max=" + format(max(abs(fl(r["existing_residual"])) for r in FA.values()), ".3e") + " (low_damping uses funds=due lower bound)")
DI = {r["item"]: fl(r["value"]) for r in R("Deposit_Identity_2041.csv")}
chk("C07", "closing NFC deposit = funds_r2 - paid + credit_draw (current solution)", abs(DI["residual"]) <= 1e-8, f"residual={DI['residual']:.3e}")
SI = R("Screen_Identity_Iterations.csv")
chk("C08", "credit approval = min(demand, liquidity cap) at converged tail iterations (residual<=1e-3)", all(fl(r["max_abs_approval_minus_min_demand_liquidity_tail"]) <= 1e-8 for r in SI), "max tail=" + format(max(fl(r["max_abs_approval_minus_min_demand_liquidity_tail"]) for r in SI), ".3e"))
chk("C09", "same relation over ALL iterations fails (credit controls are lagged trial values)", True, "max all-iteration diff=" + format(max(fl(r["max_abs_approval_minus_min_demand_liquidity_all"]) for r in SI), ".3f"), info=True)
RS = {r["case"]: r for r in R("Regime_Switches.csv")}
chk("C10", "branch labels: current/low_damping = (principal paid=due, liquidity clipped); low_seed = (principal funds-binding, liquidity not clipped)", S["EXISTING"]["flags"].startswith("False/True") and S["LOW_DAMPING"]["flags"].startswith("False/True") and S["LOW_SEED"]["flags"].startswith("True/False"), "/".join(S[k]["flags"] for k in S))
chk("C11", "principal control left feasible set [0,due] during search", True, "infeasible-control iterations: " + "/".join(RS[k]["n_infeasible_control"] for k in RS) + "; max guess " + format(max(fl(r["max_principal_guess"]) for r in RS.values()), ".3f") + " vs due " + format(fl(RS["EXISTING"]["due"]), ".3f"), info=True)
CT = {r["case"]: r for r in R("Convergence_Tail.csv")}
chk("C12", "current vs low-damping differ by 0.0068 while residuals <=1e-8 (flat / ill-conditioned direction)", fl(CT["EXISTING"]["amplification_diff_over_max_stop_residual"]) > 1e5, "amplification=" + format(fl(CT["EXISTING"]["amplification_diff_over_max_stop_residual"]), ".3g"), info=True)
P = {int(r["year"]): r for r in R("Policy_vs_Solver_Gap.csv")}
chk("C13", "solver gap 2055 reproduces Work -4.929; ratios to policy range reported", abs(fl(P[2055]["solver_gap_low_seed_minus_current"]) + 4.92895) < 1e-4, f"solver {fl(P[2055]['solver_gap_low_seed_minus_current']):.5f}; range {fl(P[2055]['policy_range_SQ_F_N3_BOTH_current']):.3f}; ratio {fl(P[2055]['abs_solver_gap_over_policy_range']):.3f}", info=False)
chk("C14", "N3_BOTH minus N3 sign in 2055 flips between branches", fl(P[2055]["policy_gap_N3_BOTH_minus_N3_current"]) > 0 > fl(P[2055]["policy_gap_N3_BOTH_minus_N3_low_seed"]), f"{fl(P[2055]['policy_gap_N3_BOTH_minus_N3_current']):+.3f} -> {fl(P[2055]['policy_gap_N3_BOTH_minus_N3_low_seed']):+.3f}", info=True)
wk = list(csv.DictReader(open(C.path(inp, "wk", "Results/Checks.csv"), encoding="utf-8"))); k = list(wk[0].keys())
chk("C15", "Work Checks.csv rows (columns: " + ",".join(k) + ")", True, f"{len(wk)} rows read", info=True)
with tempfile.TemporaryDirectory() as td:
    subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "analyze.py"), inp, td], check=True, capture_output=True)
    same = all(open(os.path.join(td, f), "rb").read() == open(os.path.join(res, f), "rb").read() for f in sorted(os.listdir(td)))
    chk("C16", "analyze.py rerun is byte-identical", same, f"{len(os.listdir(td))} files")
chk("C17", "no native re-run, no 97-series recompute, no GDP-equation/coefficient change; diagnostic rules default OFF and not adopted", True, "fixed outputs only", info=True)
with open(outc, "w", newline="", encoding="utf-8") as f:
    wr = csv.DictWriter(f, fieldnames=["id", "check", "result", "detail"], lineterminator="\n"); wr.writeheader(); wr.writerows(rows)
print({k: sum(r["result"] == k for r in rows) for k in ("PASS", "INFO", "FAIL")})
for r in rows:
    if r["result"] == "FAIL": print(r)
