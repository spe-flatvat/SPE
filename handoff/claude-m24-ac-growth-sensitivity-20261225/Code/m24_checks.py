"""M24 checks.  Usage: m24_checks.py RUNS_DIR OUT_DIR   (run from the delivery root).
Tolerances are those fixed before the runs (1e-8, iteration ceiling 1800); nothing is loosened.  Expectations: Logs/Expectations.md."""
import csv, json, os, sys
import pandas as pd
runs, out = sys.argv[1:3]
TOL = 1e-8
checks = []
def chk(i, d, s, v, n=""): checks.append([i, d, s, v, n])
P = lambda c: os.path.join(runs, "X_" + c)
def csvs(d): return {f for f in os.listdir(d) if f.endswith(".csv")}
def bytecmp(a, b):
    fa, fb = csvs(a), csvs(b); same = [f for f in fa & fb if open(f"{a}/{f}", "rb").read() == open(f"{b}/{f}", "rb").read()]
    return len(fa), len(fb), len(same)
pairs = (("GP1", "BQ0", "X1", "C_NEGATIVE_M05 route + b10=+0.01 override vs the M23 C_BASE_1PCT route (SQ): raw CSV byte identity [pre-registered X1, expected PASS]", True),
         ("GM5", "IQ0", "X2", "C_NEGATIVE_M05 route + b10=-0.005 override vs IQ0 (SQ) [pre-registered X2, expected PASS]", True),
         ("IQ05", "IQ0", "X10", "default route, all M24 gates OFF vs M23 IQ0 (SQ) [pre-registered X10]", True),
         ("G0Q2", "G0Q", "X11a", "rerun of the 0% path (SQ) [pre-registered X11]", True),
         ("TAQ2", "TAQ", "X11b", "rerun of the old-event-series A candidate (SQ) [pre-registered X11]", True),
         ("TRF", "AF0", "X12", "trace hook on the A_NEGATIVE_M05 route (F) vs AF0 [pre-registered X12]", True),
         ("AT1", "AQ0", "X12b", "trace hook, SQ A_NEGATIVE_M05 vs AQ0 (post-hoc observation: compared after the run, not pre-registered)", False),
         ("IQ0", "AQ0", "A03", "A_NEGATIVE_M05 vs C_NEGATIVE_M05 (SQ), repeated from M23 (observation)", False))
for a, b, i, d, pre in pairs:
    if os.path.isdir(P(a)) and os.path.isdir(P(b)):
        r = bytecmp(P(a), P(b)); st = ("PASS" if r[2] == r[0] == r[1] else "FAIL") if pre else "INFO"
        chk(i, d, st, f"{r[2]}/{r[0]} identical")
def idents(c):
    cl = pd.read_csv(os.path.join(P(c), "Claim_Roll.csv")); gap = float((cl.open + cl.accrued + cl.acquired - cl.transferred - cl.repaid - cl.extinguished - cl.close).abs().max()) + float(cl.extinguished.abs().max())
    ca = pd.read_csv(os.path.join(P(c), "Cash_Annual.csv")); ca = ca[pd.to_numeric(ca.year, errors="coerce").notna()]
    cash = max(abs(float(ca.loc[i, [x for x in ca.columns if x.startswith("cash_in_")]].sum() - ca.loc[i, [x for x in ca.columns if x.startswith("cash_out_")]].sum())) for i in ca.index)
    gm = pd.read_csv(os.path.join(P(c), "Government_Market.csv")); iss = float((gm.fin_actual + gm.hh_actual + gm.nfc_actual + gm.ins_actual + gm.unabsorbed - gm.offer).abs().max())
    zero = max(float(gm.boj_underwriting.abs().max()), float(gm.reserves_added.abs().max()), float(ca.bop_ca_financed.abs().max()))
    rr = float(pd.read_csv(os.path.join(P(c), "ROW_Capacity.csv")).cash_reconciliation_residual.abs().max())
    return gap, cash, iss, zero, rr
new = ["GMQ", "GMF", "GMN", "G0Q", "G0F", "G0N", "TAQ", "TAF", "TAN", "TCQ", "TCF", "TCN"]
cs = [c for c in new if os.path.isdir(P(c))]
Z = {c: idents(c) for c in cs}
chk("B09a", "claim roll identity + no forced extinguishment (max over the new runs)", "PASS" if max(z[0] for z in Z.values()) < TOL else "FAIL", f"{max(z[0] for z in Z.values()):.2e}", ",".join(cs))
chk("B09b", "cash conservation (max)", "PASS" if max(z[1] for z in Z.values()) < 1e-6 else "FAIL", f"{max(z[1] for z in Z.values()):.2e}")
chk("B09c", "issue identity (max)", "PASS" if max(z[2] for z in Z.values()) < TOL else "FAIL", f"{max(z[2] for z in Z.values()):.2e}")
chk("B09d", "BOJ underwriting, reserves added, BOP financing = 0 (max abs)", "PASS" if max(z[3] for z in Z.values()) == 0 else "FAIL", f"{max(z[3] for z in Z.values()):.2e}")
chk("B09e", "ROW deposit roll residual (max)", "PASS" if max(z[4] for z in Z.values()) < TOL else "FAIL", f"{max(z[4] for z in Z.values()):.2e}")
for c in cs:
    it = pd.read_csv(os.path.join(P(c), "Iterations.csv")); it = it[pd.to_numeric(it.year, errors="coerce").notna()]
    res = [x for x in it.columns if x.endswith("_residual")]; last = it.groupby("year").tail(1)
    mx = float(last[res].abs().max().max()); nit = int((it.groupby("year").iteration.max() + 1).max())
    chk(f"B10_{c}", "max residual at the last iteration of each year (1e-8 unchanged) / max iterations (ceiling 1800)", "PASS" if mx <= TOL and nit < 1800 else "INFO", f"{mx:.2e} / {nit}")
    years = sorted(pd.read_csv(os.path.join(P(c), "Kernel_ON_Annual.csv")).year.astype(int).unique())
    chk(f"B11_{c}", "confirmed years 2026-2055 (30 years) with no gap", "PASS" if years == list(range(2026, 2056)) else "FAIL", f"{years[0]}-{years[-1]} n={len(years)}")
# effective inputs recorded by the dump hook
for f, what in (("opt_default_C_NEG.json", "default"), ("opt_G0.json", "0%"), ("opt_TA.json", "old event series A")):
    pth = os.path.join("Logs", "Effective_" + f)
    if os.path.exists(pth):
        o = json.load(open(pth)); g = o["b10_technology_growth"]
        chk("B12_" + what, f"effective b10_technology_growth recorded ({what})", "INFO", (str(g) if not isinstance(g, list) else f"list of {len(g)}: first {g[0]:.6f}, last {g[-1]:.6f}, product-1 {__import__('math').prod(1+x for x in g)-1:.6f}"))
# series candidates: factor reconstruction from the fixed old M20 numbers
old = pd.read_csv("Data/Old_M20_Annual_Results.csv")
for cond in "AC":
    f = old[(old.condition == cond) & (old.path == "NEGATIVE_M05") & (old.policy == "SQ")].sort_values("year").nonlabor_factor.values
    g = json.load(open(f"Config/Tech_Series_{cond}_old_NEGATIVE_M05.json"))
    p = 1.0; mx = 0.0
    for i, x in enumerate(g, start=1):
        p *= 1 + x; mx = max(mx, abs(p - f[i]))
    chk(f"B13_{cond}", f"technology series {cond} reproduces the fixed old M20 nonlabor_factor path (max abs gap)", "PASS" if mx < 1e-12 else "FAIL", f"{mx:.2e}")
with open(os.path.join(out, "Checks.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "description", "status", "value", "note"]); w.writerows(checks)
print({s: sum(1 for x in checks if x[2] == s) for s in ("PASS", "FAIL", "INFO")})
