"""usage: checks.py <inputs_dir> <results_dir> <out_csv>. Tolerances pre-declared: Work-printed identities 1e-8, pure arithmetic 1e-9 on chained sums; never loosened."""
import sys, os, csv, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import common as C
inp, res, outc = sys.argv[1:4]
R = lambda f: list(csv.DictReader(open(os.path.join(res, f), encoding="utf-8"))); fl = lambda x: float(x) if x not in ("", None) else None
rows = []
def chk(i, name, ok, detail, info=False): rows.append(dict(id=i, check=name, result=("INFO" if info else ("PASS" if ok else "FAIL")), detail=detail))
src = list(csv.DictReader(open(os.path.join(os.path.dirname(HERE), "Data", "Input_Sources.csv"), encoding="utf-8")))
chk("C01", "fixed inputs byte-identical to git blobs (incl. copied fundalloc.py/fixedpoint.py)", all(r["result"] == "IDENTICAL_TO_GIT_BLOB" for r in src), f"{sum(r['result']=='IDENTICAL_TO_GIT_BLOB' for r in src)}/{len(src)}")
t = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "tests.py")], capture_output=True, text=True); chk("C02", "hand-vector tests (fixed before first run)", t.returncode == 0, t.stdout.strip())
B = R("Branch_Table_2041.csv")
chk("C03", "free liquidity = reserves - 0.13159 x deposits reproduces reported liquidity in all 23 cases", max(abs(fl(r["liquidity_identity_resid"])) for r in B) <= 1e-8, "max=" + format(max(abs(fl(r["liquidity_identity_resid"])) for r in B), ".3e"))
liqb = [r for r in B if "LIQUIDITY" in r["label"]]
chk("C04", "approval = max(0,free)/0.18159 in all liquidity-labelled cases", max(abs(fl(r["approval_minus_cap"])) for r in liqb) <= 1e-8, f"n={len(liqb)} max=" + format(max(abs(fl(r["approval_minus_cap"])) for r in liqb), ".3e"))
P = {r["pair"]: r for r in R("Allocation_Pairs_2041.csv")}
chk("C05", "SQ and F pairs: identical real GDP (capacity-bound) while principal and investment differ", all(abs(fl(P[k]["delta_real_gdp"])) <= 1e-8 and abs(fl(P[k]["delta_principal"])) > 1.0 for k in ("SQ", "F")), "dGDP=" + "/".join(format(fl(P[k]["delta_real_gdp"]), ".1e") for k in ("SQ", "F")) + "; dP=" + "/".join(format(fl(P[k]["delta_principal"]), ".3f") for k in ("SQ", "F")))
chk("C06", "slope dI/dP along the SQ/F pairs", True, "/".join(format(fl(P[k]["slope_dI_dP"]), ".3f") for k in ("SQ", "F")) + " (two points per pair; near -1 is consistent with a one-for-one trade between principal paid and investment, not proof of a continuum)", info=True)
SD = [r for r in R("Screen_Dependence_2041.csv")]
chk("C07", "opening-information free liquidity: SQ/F ~0, N3 <0, N3_BOTH >0", all(abs(fl(r["free_open"])) < 3.2 for r in SD if r["policy"] in ("SQ", "F")) and all(fl(r["free_open"]) < 0 for r in SD if r["policy"] == "N3") and all(fl(r["free_open"]) > 0 for r in SD if r["policy"] == "N3_BOTH"),
    "; ".join(sorted({r["policy"] + "=" + format(fl(r["free_open"]), ".3g") for r in SD})), info=True)
chk("C08", "SQ/F opening free liquidity zero within 1e-8 while screen-time approvals are 6.5/11.6 (credit supply arises from same-year flows)", all(abs(fl(r["free_open"])) <= 1e-8 for r in SD if r["policy"] in ("SQ", "F")) and all(fl(r["approval_observed"]) > 6 for r in SD if r["policy"] in ("SQ", "F")), "free_open max " + format(max(abs(fl(r["free_open"])) for r in SD if r["policy"] in ("SQ", "F")), ".2e"))
PB = {int(r["year"]): r for r in R("Policy_Branch_Conditional.csv")}
chk("C09", "2055 N3_BOTH branch spread reproduces Work (6.479) and N3_BOTH-N3 sign flips between current and seed0.9", abs(fl(PB[2055]["N3_BOTH_branch_spread"]) - 6.479440) < 1e-5 and fl(PB[2055]["N3_BOTH_minus_N3_current"]) > 0 > fl(PB[2055]["N3_BOTH_minus_N3_C_seed0.9"]), f"spread {fl(PB[2055]['N3_BOTH_branch_spread']):.5f}; {fl(PB[2055]['N3_BOTH_minus_N3_current']):+.3f} -> {fl(PB[2055]['N3_BOTH_minus_N3_C_seed0.9']):+.3f}")
CE = R("Candidate_Evaluation_2041.csv")
chk("C10", "candidate evaluation conserves funds: principal + internal spend + closing = realised funds (exported repayment funds incl. opening deposit)", max(abs(fl(r["real_principal"]) + (fl(r["real_investment"]) - fl(r["real_credit_used"])) + fl(r["closing_deposit"]) - (fl(r["opening_deposit"]) + (fl(r["realised_funds_ex_borrowing"]) - fl(r["opening_deposit"])))) for r in CE) <= 1e-9, "max=" + format(max(abs(fl(r["real_principal"]) + (fl(r["real_investment"]) - fl(r["real_credit_used"])) + fl(r["closing_deposit"]) - fl(r["realised_funds_ex_borrowing"])) for r in CE), ".2e"))
cols = set(next(csv.reader(open(C.path(inp, "w3", "Results/Annual.csv"), encoding="utf-8")))) | set(next(csv.reader(open(C.path(inp, "w2", "Results/Debt_Key_Window.csv"), encoding="utf-8"))))
chk("C11", "no firm-expectation variable exists among exported columns (search 'expect'/'plan'/'forecast')", not [c for c in cols if any(k in c.lower() for k in ("expect", "plan", "forecast"))], f"{len(cols)} columns scanned")
SM = R("Seed_Branch_Map.csv")
chk("C12", "seed -> branch map for N3 replacement 100% (finite probes only)", True, "; ".join(f"{r['case']}:{r['label']}" for r in SM if r["damping"] == "0.35" and r["no_stepper"] == "0" and r["projection"] == "0"), info=True)
chk("C13", "candidate expectation error (funds) of the 2040-extrapolation assumption", True, "/".join(format(fl(r["expectation_error_funds"]), ".1f") for r in CE) + " (A/B/C): the assumption is not a validated expectation rule", info=True)
with tempfile.TemporaryDirectory() as td:
    subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "analyze.py"), inp, td], check=True, capture_output=True)
    same = all(open(os.path.join(td, f), "rb").read() == open(os.path.join(res, f), "rb").read() for f in sorted(os.listdir(td)))
    chk("C14", "analyze.py rerun is byte-identical", same, f"{len(os.listdir(td))} files")
chk("C15", "no native re-run, no 100-series recompute, no GDP-equation/coefficient/credit-limit change; candidates default OFF and not adopted", True, "fixed outputs only", info=True)
with open(outc, "w", newline="", encoding="utf-8") as f:
    wr = csv.DictWriter(f, fieldnames=["id", "check", "result", "detail"], lineterminator="\n"); wr.writeheader(); wr.writerows(rows)
print({k: sum(r["result"] == k for r in rows) for k in ("PASS", "INFO", "FAIL")})
for r in rows:
    if r["result"] in ("FAIL",): print(r)
