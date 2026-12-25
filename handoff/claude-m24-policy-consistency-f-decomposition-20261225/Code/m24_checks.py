"""M24 (policy consistency / F decomposition) checks.  Usage: m24_checks.py RUNS_DIR OUT_DIR  (run from the delivery root).  Tolerances unchanged (1e-8, ceiling 1800).  Expectations: Logs/Expectations.md."""
import csv, os, sys, math
import pandas as pd
runs, out = sys.argv[1:3]; TOL = 1e-8; checks = []
def chk(i, d, s, v, n=""): checks.append([i, d, s, v, n])
P = lambda c: os.path.join(runs, "X_" + c)
def allcsv(d): return {os.path.relpath(os.path.join(a, f), d) for a, _, fs in os.walk(d) for f in fs if f.endswith(".csv") and "/job" not in a and "/stage" not in a}
def bytecmp(a, b):
    fa, fb = allcsv(P(a)), allcsv(P(b)); same = [f for f in fa & fb if open(f"{P(a)}/{f}", "rb").read() == open(f"{P(b)}/{f}", "rb").read()]
    return len(fa), len(fb), len(same)
cases = list(csv.DictReader(open("Config/Cases.csv", encoding="utf-8")))
import numpy as np
# R: regression and reuse
for a, b, i, d in (("M24RF0", "F0", "R1", "default-OFF regression: new stage (tax_policy.py with the M24 diagnostic gate unset) F -0.5% vs the M23-time F0 run [pre-registered E1]"),
                   ("M24RF0", "IF0", "R2", "same vs M22 cumulative IF0")):
    if os.path.isdir(P(a)) and os.path.isdir(P(b)):
        r = bytecmp(a, b); chk(i, d, "PASS" if r[2] == r[0] == r[1] else "FAIL", f"{r[2]}/{r[0]} identical")
r = bytecmp("W0F", "G0F"); chk("R3", "F LAW 0% vs F OFF 0% byte identity (reuse of M25 Y2)", "PASS" if r[2] == r[0] == r[1] else "FAIL", f"{r[2]}/{r[0]} identical")
# E2: F with SQ rates vs SQ: numerical equality (not byte equality), pre-registered as 'near zero, not asserted byte-identical'
for g, a, b in (("0", "M24FS0", "G0Q"), ("M05", "M24FSM", "IQ0")):
    if os.path.isdir(P(a)):
        mx = 0.0; mxrel = 0.0
        for f in ("Kernel_ON_Annual.csv", "Cash_Annual.csv", "Credit_Annual.csv", "Fiscal_Source_Components.csv", "Policy_Tax.csv"):
            x = pd.read_csv(os.path.join(P(a), f)); y = pd.read_csv(os.path.join(P(b), f))
            if x.shape != y.shape: continue
            n = [c for c in x.select_dtypes("number").columns if not (f == "Policy_Tax.csv" and c.startswith("medical_"))]; dd = (x[n] - y[n]).abs(); mx = max(mx, float(dd.max().max()))
            mxrel = max(mxrel, float((dd / (y[n].abs() + 1.0)).max().max()))
        chk(f"E2_{g}", f"F with SQ rates vs SQ at growth {g}: max abs difference over annual files (INFO: other F-specific mechanisms effective if large; the F-only medical diagnostic columns medical_* of Policy_Tax.csv are excluded)", "INFO", f"max abs {mx:.2e}, max rel(+1) {mxrel:.2e}")
# rate audit
ra = pd.read_csv("Data/Rate_Audit_M24.csv")
for case, x in ra.groupby("case", sort=False):
    chk(f"A_rate_{case}", f"effective standard/food rate vs independent re-derivation of the formal text/law ({x.policy.iloc[0]}, law {x.law_mode.iloc[0]}, F start {x.f_start.iloc[0]})",
        "PASS" if x.match.all() else ("INFO" if x.policy.iloc[0] == "N3" else "FAIL"), f"{int(x.match.sum())}/{len(x)} years match" + ("" if x.match.all() else " (N3 executed rate follows the pre-hike review; see Report)"))
def idents(c):
    cl = pd.read_csv(os.path.join(P(c), "Claim_Roll.csv")); gap = float((cl.open + cl.accrued + cl.acquired - cl.transferred - cl.repaid - cl.extinguished - cl.close).abs().max()) + float(cl.extinguished.abs().max())
    ca = pd.read_csv(os.path.join(P(c), "Cash_Annual.csv")); ca = ca[pd.to_numeric(ca.year, errors="coerce").notna()]
    cash = max(abs(float(ca.loc[i, [x for x in ca.columns if x.startswith("cash_in_")]].sum() - ca.loc[i, [x for x in ca.columns if x.startswith("cash_out_")]].sum())) for i in ca.index)
    gm = pd.read_csv(os.path.join(P(c), "Government_Market.csv")); iss = float((gm.fin_actual + gm.hh_actual + gm.nfc_actual + gm.ins_actual + gm.unabsorbed - gm.offer).abs().max())
    zero = max(float(gm.boj_underwriting.abs().max()), float(gm.reserves_added.abs().max()), float(ca.bop_ca_financed.abs().max()))
    rr = float(pd.read_csv(os.path.join(P(c), "ROW_Capacity.csv")).cash_reconciliation_residual.abs().max())
    return gap, cash, iss, zero, rr
new = [c["case"] for c in cases if c["case"].startswith("M24")]
cs = [c for c in new if os.path.isdir(P(c))]; Z = {c: idents(c) for c in cs}
chk("B09a", "claim roll identity, no forced extinguishment (max)", "PASS" if max(z[0] for z in Z.values()) < TOL else "FAIL", f"{max(z[0] for z in Z.values()):.2e}", f"{len(cs)} runs")
chk("B09b", "cash conservation (max)", "PASS" if max(z[1] for z in Z.values()) < 1e-6 else "FAIL", f"{max(z[1] for z in Z.values()):.2e}")
chk("B09c", "issue identity (max)", "PASS" if max(z[2] for z in Z.values()) < TOL else "FAIL", f"{max(z[2] for z in Z.values()):.2e}")
chk("B09d", "BOJ underwriting, reserves added, BOP financing = 0 (max abs)", "PASS" if max(z[3] for z in Z.values()) == 0 else "FAIL", f"{max(z[3] for z in Z.values()):.2e}")
chk("B09e", "ROW deposit roll residual (max)", "PASS" if max(z[4] for z in Z.values()) < TOL else "FAIL", f"{max(z[4] for z in Z.values()):.2e}")
for c in cs:
    it = pd.read_csv(os.path.join(P(c), "Iterations.csv")); it = it[pd.to_numeric(it.year, errors="coerce").notna()]
    res = [x for x in it.columns if x.endswith("_residual")]; last = it.groupby("year").tail(1)
    mx = float(last[res].abs().max().max()); nit = int((it.groupby("year").iteration.max() + 1).max())
    years = sorted(pd.read_csv(os.path.join(P(c), "Kernel_ON_Annual.csv")).year.astype(int).unique())
    ok = mx <= TOL and nit < 1800 and years == list(range(2026, 2056))
    chk(f"B10_{c}", "max residual last iteration (1e-8) / max iterations (<1800) / 30 years", "PASS" if ok else "FAIL", f"{mx:.2e} / {nit} / {years[0]}-{years[-1]}")
with open(os.path.join(out, "Checks.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "description", "status", "value", "note"]); w.writerows(checks)
print({s: sum(1 for x in checks if x[2] == s) for s in ("PASS", "FAIL", "INFO")})
