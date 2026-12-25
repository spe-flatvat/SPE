"""M25 checks.  Usage: m25_checks.py RUNS_DIR OUT_DIR  (run from the delivery root).  Tolerances unchanged (1e-8, ceiling 1800).  Expectations: Logs/Expectations.md."""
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
tag = {(c["profile"], c["policy"]): c["case"] for c in cases}
pairs = [("M0", "IQ0", "R1", "LAW OFF -0.5% SQ (M23 run M0) vs M24 IQ0 [basis for reuse]", True), ("F0", "IF0", "R2", "same for F", True), ("N30", "IN0", "R3", "same for N3", True),
         ("SQL3", "SQL", "Y9a", "stage regression: LAW -0.5% SQ rerun vs the M23-time run [pre-registered Y9]", True), ("W0Q2", "W0Q", "Y9b", "LAW 0% SQ rerun [pre-registered Y9]", True)]
for g in ("M05", "M025", "0", "P025", "P050", "P100"):
    off_f = tag.get((f"G_{g}_OFF", "F")); on_f = tag.get((f"G_{g}_LAW", "F"))
    if off_f and on_f and os.path.isdir(P(off_f)) and os.path.isdir(P(on_f)): pairs.append((on_f, off_f, f"Y2_{g}", f"F: LAW ON vs OFF byte identity at growth {g} [pre-registered Y2: expected identical]", True))
for a, b, i, d, pre in pairs:
    if os.path.isdir(P(a)) and os.path.isdir(P(b)):
        r = bytecmp(a, b); chk(i, d, "PASS" if r[2] == r[0] == r[1] else "FAIL", f"{r[2]}/{r[0]} identical")
def idents(c):
    cl = pd.read_csv(os.path.join(P(c), "Claim_Roll.csv")); gap = float((cl.open + cl.accrued + cl.acquired - cl.transferred - cl.repaid - cl.extinguished - cl.close).abs().max()) + float(cl.extinguished.abs().max())
    ca = pd.read_csv(os.path.join(P(c), "Cash_Annual.csv")); ca = ca[pd.to_numeric(ca.year, errors="coerce").notna()]
    cash = max(abs(float(ca.loc[i, [x for x in ca.columns if x.startswith("cash_in_")]].sum() - ca.loc[i, [x for x in ca.columns if x.startswith("cash_out_")]].sum())) for i in ca.index)
    gm = pd.read_csv(os.path.join(P(c), "Government_Market.csv")); iss = float((gm.fin_actual + gm.hh_actual + gm.nfc_actual + gm.ins_actual + gm.unabsorbed - gm.offer).abs().max())
    zero = max(float(gm.boj_underwriting.abs().max()), float(gm.reserves_added.abs().max()), float(ca.bop_ca_financed.abs().max()))
    rr = float(pd.read_csv(os.path.join(P(c), "ROW_Capacity.csv")).cash_reconciliation_residual.abs().max())
    return gap, cash, iss, zero, rr
new = [c["case"] for c in cases if c["case"][0] in "WO" or c["case"] in ("SQL", "FL", "N3L")]
cs = [c for c in new if os.path.isdir(P(c))]; Z = {c: idents(c) for c in cs}
chk("B09a", "claim roll identity, no forced extinguishment (max)", "PASS" if max(z[0] for z in Z.values()) < TOL else "FAIL", f"{max(z[0] for z in Z.values()):.2e}", f"{len(cs)} runs")
chk("B09b", "cash conservation (max)", "PASS" if max(z[1] for z in Z.values()) < 1e-6 else "FAIL", f"{max(z[1] for z in Z.values()):.2e}")
chk("B09c", "issue identity (max)", "PASS" if max(z[2] for z in Z.values()) < TOL else "FAIL", f"{max(z[2] for z in Z.values()):.2e}")
chk("B09d", "BOJ underwriting, reserves added, BOP financing = 0 (max abs)", "PASS" if max(z[3] for z in Z.values()) == 0 else "FAIL", f"{max(z[3] for z in Z.values()):.2e}")
chk("B09e", "ROW deposit roll residual (max)", "PASS" if max(z[4] for z in Z.values()) < TOL else "FAIL", f"{max(z[4] for z in Z.values()):.2e}")
bad = []
for c in cs:
    it = pd.read_csv(os.path.join(P(c), "Iterations.csv")); it = it[pd.to_numeric(it.year, errors="coerce").notna()]
    res = [x for x in it.columns if x.endswith("_residual")]; last = it.groupby("year").tail(1)
    mx = float(last[res].abs().max().max()); nit = int((it.groupby("year").iteration.max() + 1).max())
    years = sorted(pd.read_csv(os.path.join(P(c), "Kernel_ON_Annual.csv")).year.astype(int).unique())
    if not (mx <= TOL and nit < 1800 and years == list(range(2026, 2056))): bad.append(c)
    chk(f"B10_{c}", "max residual last iteration (1e-8) / max iterations (<1800) / 30 years", "PASS" if c not in bad else "FAIL", f"{mx:.2e} / {nit} / {years[0]}-{years[-1]}")
# tax-rate effective connection (Y3): food rate by year, SQ/N3 LAW vs OFF
exp = {2026: .08, 2027: .0275, 2028: .01, 2029: .0625, 2030: .08}
for g in ("M05", "0", "P050"):
    for pol, off_exp in (("SQ", exp), ("N3", {2026: .08, 2027: .08, 2028: .08, 2029: .08, 2030: .10})):
        c = tag.get((f"G_{g}_LAW", pol))
        if not c or not os.path.isdir(P(c)): continue
        p = pd.read_csv(os.path.join(P(c), "Policy_Tax.csv")).set_index("year")
        want = {2027: .0275, 2028: .01, 2029: .0625, 2030: .08} if pol == "SQ" else {2027: .0275, 2028: .01, 2029: .0625}
        gap = max(abs(float(p.loc[y, "rate_food"]) - v) for y, v in want.items())
        chk(f"Y3_{pol}_{g}", f"effective food VAT rate {pol} LAW at growth {g}: 2027 2.75%, 2028 1%, 2029 6.25%" + (", 2030 8%" if pol == "SQ" else ""), "PASS" if gap < 1e-9 else "FAIL", f"max gap {gap:.1e}")
with open(os.path.join(out, "Checks.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "description", "status", "value", "note"]); w.writerows(checks)
print({s: sum(1 for x in checks if x[2] == s) for s in ("PASS", "FAIL", "INFO")})
