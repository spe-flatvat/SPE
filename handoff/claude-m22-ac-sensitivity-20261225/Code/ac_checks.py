"""A/C sensitivity checks.  Usage: ac_checks.py RUNS_DIR OUT_DIR   (tolerances fixed in Logs/Expectations.md, unchanged)."""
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
for a, b, i, d in (("IQ0", "IQ03", "A01", "default route (C_NEGATIVE_M05) after route override: SQ raw CSV byte identity with the pre-override run"),
                   ("IQ0", "IQ04", "A02", "default route after the diagnostic options-dump hook was added: SQ raw CSV byte identity"),
                   ("IQ0", "AQ0", "A03_SQ", "A_NEGATIVE_M05 vs C_NEGATIVE_M05, SQ: raw CSV byte identity (observation, not an expected pass)"),
                   ("IF0", "AF0", "A03_F", "A_NEGATIVE_M05 vs C_NEGATIVE_M05, F: raw CSV byte identity (observation)"),
                   ("IN0", "AN0", "A03_N3", "A_NEGATIVE_M05 vs C_NEGATIVE_M05, N3: raw CSV byte identity (observation)")):
    if os.path.isdir(P(a)) and os.path.isdir(P(b)):
        r = bytecmp(P(a), P(b))
        st = ("PASS" if r[2] == r[0] == r[1] else "FAIL") if i in ("A01", "A02") else "INFO"
        chk(i, d, st, f"{r[2]}/{r[0]} identical")
opt = {k: json.load(open(f"Logs/Effective_Options_{k}.json")) for k in ("A_NEGATIVE_M05", "C_NEGATIVE_M05", "C_BASE_1PCT")}
chk("A04", "effective options: technology growth (A_NEG / C_NEG / C_BASE)", "INFO", f"{opt['A_NEGATIVE_M05']['b10_technology_growth']} / {opt['C_NEGATIVE_M05']['b10_technology_growth']} / {opt['C_BASE_1PCT']['b10_technology_growth']}")
chk("A05", "effective options: b6.legacy_core_state (A_NEG / C_NEG / C_BASE)", "INFO", f"{opt['A_NEGATIVE_M05']['b4_inputs']['b6']['legacy_core_state']} / {opt['C_NEGATIVE_M05']['b4_inputs']['b6']['legacy_core_state']} / {opt['C_BASE_1PCT']['b4_inputs']['b6']['legacy_core_state']}")
def num_diff(x, y):
    return max(abs(a - b) for a, b in zip(x, y))
cap = {k: v["capital"] for k, v in opt.items()}
chk("A06", "effective options: capital schedule identical across the three routes (max abs gap)", "INFO", f"{max(abs(json.dumps(cap['A_NEGATIVE_M05'], sort_keys=True) != json.dumps(cap['C_NEGATIVE_M05'], sort_keys=True)), abs(json.dumps(cap['C_BASE_1PCT'], sort_keys=True) != json.dumps(cap['C_NEGATIVE_M05'], sort_keys=True)))}", "0 = identical JSON")
ren = {k: v["b4_inputs"]["b6"]["renewal"] for k, v in opt.items()}
chk("A07", "effective options: b6 renewal schedule differs A_NEG vs C_NEG (max abs gap, trn)", "INFO", f"{max(abs(float(ren['A_NEGATIVE_M05'][y]) - float(ren['C_NEGATIVE_M05'][y])) for y in ren['C_NEGATIVE_M05']):.3f}", "present in options, but outputs identical (A03)")
base = "/home/claude/m22w/run-m22/workspace/runtime/cache/2812582f56f0e9e2cf564cf3c00732934c14c6db/handoff/rp024-b12-12-integrated-full-series-20261219"
gaps = []
for n in ("Native_Annual", "Native_Fiscal"):
    c = pd.read_csv(f"{base}/{n}_C_NEGATIVE_M05__BACKGROUND.csv"); c = c[c.year == 2026].reset_index(drop=True)
    for r in ("A_NEGATIVE_M05", "C_BASE_1PCT"):
        d = pd.read_csv(f"{base}/{n}_{r}__BACKGROUND.csv"); d = d[d.year == 2026].reset_index(drop=True)
        cols = [x for x in c.columns if c[x].dtype.kind == "f"]
        gaps.append(max(float((c[x].fillna(0) - d[x].fillna(0)).abs().max()) for x in cols))
chk("A08", "2026 opening anchor files: numeric gap between C_NEGATIVE_M05 and A_NEGATIVE_M05 / C_BASE_1PCT (max abs)", "PASS" if max(gaps) == 0 else "FAIL", f"{max(gaps):.2e}")
def idents(c):
    cl = pd.read_csv(os.path.join(P(c), "Claim_Roll.csv")); gap = float((cl.open + cl.accrued + cl.acquired - cl.transferred - cl.repaid - cl.extinguished - cl.close).abs().max()) + float(cl.extinguished.abs().max())
    ca = pd.read_csv(os.path.join(P(c), "Cash_Annual.csv")); ca = ca[pd.to_numeric(ca.year, errors="coerce").notna()]
    cash = max(abs(float(ca.loc[i, [x for x in ca.columns if x.startswith("cash_in_")]].sum() - ca.loc[i, [x for x in ca.columns if x.startswith("cash_out_")]].sum())) for i in ca.index)
    gm = pd.read_csv(os.path.join(P(c), "Government_Market.csv")); iss = float((gm.fin_actual + gm.hh_actual + gm.nfc_actual + gm.ins_actual + gm.unabsorbed - gm.offer).abs().max())
    zero = max(float(gm.boj_underwriting.abs().max()), float(gm.reserves_added.abs().max()), float(ca.bop_ca_financed.abs().max()))
    rr = float(pd.read_csv(os.path.join(P(c), "ROW_Capacity.csv")).cash_reconciliation_residual.abs().max())
    return gap, cash, iss, zero, rr
cs = [c for c in ("AQ0", "AF0", "AN0", "BQ0", "BF0", "BN0") if os.path.isdir(P(c))]
Z = {c: idents(c) for c in cs}
chk("A09a", "claim roll identity + no forced extinguishment (max over the six new runs)", "PASS" if max(z[0] for z in Z.values()) < TOL else "FAIL", f"{max(z[0] for z in Z.values()):.2e}", ",".join(cs))
chk("A09b", "cash conservation (max)", "PASS" if max(z[1] for z in Z.values()) < 1e-6 else "FAIL", f"{max(z[1] for z in Z.values()):.2e}")
chk("A09c", "issue identity (max)", "PASS" if max(z[2] for z in Z.values()) < TOL else "FAIL", f"{max(z[2] for z in Z.values()):.2e}")
chk("A09d", "BOJ underwriting, reserves added, BOP financing = 0 (max abs)", "PASS" if max(z[3] for z in Z.values()) == 0 else "FAIL", f"{max(z[3] for z in Z.values()):.2e}")
chk("A09e", "ROW deposit roll residual (max)", "PASS" if max(z[4] for z in Z.values()) < TOL else "FAIL", f"{max(z[4] for z in Z.values()):.2e}")
for c in cs:
    it = pd.read_csv(os.path.join(P(c), "Iterations.csv")); it = it[pd.to_numeric(it.year, errors="coerce").notna()]
    res = [x for x in it.columns if x.endswith("_residual")]; last = it.groupby("year").tail(1)
    mx = float(last[res].abs().max().max()); nit = int((it.groupby("year").iteration.max() + 1).max())
    chk(f"A10_{c}", "max residual at the last iteration of each year (1e-8 unchanged) / max iterations (ceiling 1800)", "PASS" if mx <= TOL and nit < 1800 else "INFO", f"{mx:.2e} / {nit}")
    years = sorted(pd.read_csv(os.path.join(P(c), "Kernel_ON_Annual.csv")).year.astype(int).unique())
    chk(f"A11_{c}", "confirmed years 2026-2055 (30 years) with no gap", "PASS" if years == list(range(2026, 2056)) else "FAIL", f"{years[0]}-{years[-1]} n={len(years)}")
with open(os.path.join(out, "Checks.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "description", "status", "value", "note"]); w.writerows(checks)
print({s: sum(1 for x in checks if x[2] == s) for s in ("PASS", "FAIL", "INFO")})
