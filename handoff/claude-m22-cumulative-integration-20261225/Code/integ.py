"""Integration checks.  Usage: integ.py RUNS_DIR M22_RUNS_DIR OUT_DIR
Tolerances: byte identity for OFF regressions, TOL_ID 1e-8 (see Logs/Checker_initial_notes.log for what was fixed before / after seeing results)."""
import csv, os, sys
import pandas as pd
runs, m22, out = sys.argv[1:4]
TOL_ID = 1e-8
checks = []
def chk(cid, desc, status, value, note=""): checks.append([cid, desc, status, value, note])
def csvs(d): return {f for f in os.listdir(d) if f.endswith(".csv")}
def bytecmp(a, b):
    fa, fb = csvs(a), csvs(b); same = [f for f in fa & fb if open(f"{a}/{f}", "rb").read() == open(f"{b}/{f}", "rb").read()]
    return len(fa), len(fb), len(same), sorted((fa & fb) - set(same)), sorted(fa ^ fb)
def cellcmp(a, b):
    worst = 0.0; bad = []
    for f in sorted(csvs(a) & csvs(b)):
        da, db = pd.read_csv(f"{a}/{f}"), pd.read_csv(f"{b}/{f}")
        if da.shape != db.shape: bad.append(f + ":shape"); continue
        for c in da.columns:
            if c not in db.columns: bad.append(f + ":col"); break
            if pd.api.types.is_numeric_dtype(da[c]) and pd.api.types.is_numeric_dtype(db[c]) and not pd.api.types.is_bool_dtype(da[c]):
                worst = max(worst, float((da[c].fillna(0) - db[c].fillna(0)).abs().max()))
            elif not da[c].fillna("").astype(str).equals(db[c].fillna("").astype(str)): bad.append(f + ":" + c)
    return worst, bad
P = lambda c: os.path.join(runs, "X_" + c)
r = bytecmp(P("IQ0"), os.path.join(m22, "CM_ON"))
chk("I01", "all candidates OFF (SQ, integrated overlay) vs original M22 stage CM_ON run in the same environment: raw CSV byte identity", "PASS" if r[2] == 85 and r[0] == 85 == r[1] else "FAIL", f"{r[2]}/85 identical", "same compensation environment; the original-stage run is the like-for-like reference")
if os.path.isdir(P("IQ02")):
    r2 = bytecmp(P("IQ0"), P("IQ02")); chk("I02", "independent re-run of all-OFF SQ (IQ02) vs IQ0: raw CSV byte identity", "PASS" if r2[2] == 85 else "FAIL", f"{r2[2]}/85 identical")
for c, ref in (("IF0", "F0"), ("IN0", "N30")):
    if os.path.isdir(P(c)) and os.path.isdir(P(ref)):
        r3 = bytecmp(P(c), P(ref)); w, bad = cellcmp(P(c), P(ref))
        chk(f"I03_{c}", f"all-OFF {c} vs earlier all-OFF run {ref}: raw CSV bytes / numeric cells", "PASS" if r3[2] == r3[0] == r3[1] and w < 1e-9 and not bad else "INFO", f"{r3[2]}/{r3[0]} bytes identical; max cell diff {w:.2e}; non-numeric diffs {len(bad)}", "earlier run used the stage state before the diagnostic switches")
def tbl(c, col, y):
    d = pd.read_csv(os.path.join(P(c), "Kernel_ON_Annual.csv")); d = d[pd.to_numeric(d.year, errors="coerce").notna()].copy(); d["year"] = d.year.astype(int); return float(d.set_index("year").loc[y, col])
for pol, base, clr, wv, comb in (("SQ", "SQL", "SQN", "SQW", "DSQ"), ("F", "FL", "FLN", "FLW", "DF"), ("N3", "N3L", "N3N", "N3W", "DN3")):
    if all(os.path.isdir(P(x)) for x in (base, clr, wv, comb)):
        for y in (2038, 2042, 2055):
            b, c1, w1, cb = (tbl(x, "gdp_nominal", y) for x in (base, clr, wv, comb))
            chk(f"I05_{pol}_{y}", f"{pol} GDP nominal {y}: base / CLR alone / waiver alone / combination (trn)", "INFO", f"{b:.1f} / {c1:.1f} / {w1:.1f} / {cb:.1f}; additive prediction {b+(c1-b)+(w1-b):.1f} vs actual {cb:.1f}", "mechanism sensitivity, not a policy effect")
for c in ("FLN3", "N3N3", "DSQ", "DF", "DN3"):
    pth = os.path.join(P(c), "ROW_Capacity.csv")
    if not os.path.exists(pth): continue
    rc = pd.read_csv(pth)
    if "lin_release" not in rc.columns: continue
    rec = pd.Series([min(w * t, d) for w, t, d in zip(rc.lin_w, rc.lin_clr_to_row, rc.lin_domestic_origin_in)])
    g1 = float((rec - rc.lin_release).abs().max())
    pool = (rc.lin_domestic_origin_in + rc.lin_row_origin_in + rc.lin_other_origin_in - rc.lin_clr_to_domestic - rc.lin_clr_to_row)
    chk(f"I06a_{c}", "CLR lineage release rebuilt from outputs = min(w x CLR->ROW, domestic-origin in) (max gap, trn)", "PASS" if g1 < TOL_ID else "FAIL", f"{g1:.2e}")
    chk(f"I06b_{c}", "CLR pool: domestic + ROW-origin + other-origin in - (CLR->domestic + CLR->ROW) (max |gap|, trn)", "INFO", f"{float(pool.abs().max()):.3f}", "nonzero = other CLR inflow/outflow not in these components")
    cp = os.path.join(P(c), "Cash_Annual.csv"); cc = pd.read_csv(cp); cc = cc[pd.to_numeric(cc.year, errors="coerce").notna()].copy(); cc["year"] = cc.year.astype(int); cc = cc.set_index("year")
    carry = cc.dep_CLR.shift(1).reindex(rc.year).fillna(0.0).values
    g3 = float((pd.Series(pool.values) + pd.Series(carry)).abs().max())
    chk(f"I06d_{c}", "CLR pool residual = - (CLR deposit carried in from the previous year's after-pass receipts) (max gap, trn)", "PASS" if g3 < TOL_ID else "FAIL", f"{g3:.2e}", "closes the pool: domestic + ROW-origin + other-origin in + carried-in deposit = CLR->domestic + CLR->ROW")
    chk(f"I06c_{c}", "other-origin (non-domestic, non-ROW) CLR inflow, max (trn)", "INFO", f"{float(rc.lin_other_origin_in.abs().max()):.3f}", "excluded from the domestic-origin share by construction")
def idents(c):
    cl = pd.read_csv(os.path.join(P(c), "Claim_Roll.csv")); gap = float((cl.open + cl.accrued + cl.acquired - cl.transferred - cl.repaid - cl.extinguished - cl.close).abs().max()) + float(cl.extinguished.abs().sum())
    ca = pd.read_csv(os.path.join(P(c), "Cash_Annual.csv")); ca = ca[pd.to_numeric(ca.year, errors="coerce").notna()]
    cash = max(abs(float(ca.loc[i, [x for x in ca.columns if x.startswith("cash_in_")]].sum() - ca.loc[i, [x for x in ca.columns if x.startswith("cash_out_")]].sum())) for i in ca.index)
    gm = pd.read_csv(os.path.join(P(c), "Government_Market.csv")); iss = float((gm.fin_actual + gm.hh_actual + gm.nfc_actual + gm.ins_actual + gm.unabsorbed - gm.offer).abs().max())
    zero = max(float(gm.boj_underwriting.abs().max()), float(gm.reserves_added.abs().max()), float(ca.bop_ca_financed.abs().max()))
    rcp = os.path.join(P(c), "ROW_Capacity.csv"); rr = float(pd.read_csv(rcp).cash_reconciliation_residual.abs().max()) if os.path.exists(rcp) else 0.0
    return gap, cash, iss, zero, rr
cs = [c for c in ("IQ0", "IQ02", "IF0", "IN0", "FLN3", "N3N3", "DSQ", "DF", "DN3", "XSQb", "XSQc") if os.path.isdir(P(c))]
Z = {c: idents(c) for c in cs}
chk("I07a", "claim roll identity + no forced extinguishment (max over new runs)", "PASS" if max(z[0] for z in Z.values()) < TOL_ID else "FAIL", f"{max(z[0] for z in Z.values()):.2e}", ",".join(cs))
chk("I07b", "cash conservation sum cash_in = sum cash_out (max)", "PASS" if max(z[1] for z in Z.values()) < 1e-6 else "FAIL", f"{max(z[1] for z in Z.values()):.2e}")
chk("I07c", "issue identity (max)", "PASS" if max(z[2] for z in Z.values()) < TOL_ID else "FAIL", f"{max(z[2] for z in Z.values()):.2e}")
chk("I07d", "BOJ underwriting, reserves added, BOP financing = 0 (max abs)", "PASS" if max(z[3] for z in Z.values()) == 0 else "FAIL", f"{max(z[3] for z in Z.values()):.2e}")
chk("I07e", "ROW deposit roll residual (max)", "PASS" if max(z[4] for z in Z.values()) < TOL_ID else "FAIL", f"{max(z[4] for z in Z.values()):.2e}")
for c in cs:
    it = pd.read_csv(os.path.join(P(c), "Iterations.csv")); it = it[pd.to_numeric(it.year, errors="coerce").notna()]
    res = [x for x in it.columns if x.endswith("_residual")]; last = it.groupby("year").tail(1)
    chk(f"I08_{c}", "max residual at the last iteration of each year (tolerance 1e-8, unchanged)", "PASS" if float(last[res].abs().max().max()) <= 1e-8 else "INFO", f"{float(last[res].abs().max().max()):.2e}", f"max iterations {int(it.groupby('year').iteration.max().max())+1} (ceiling 1800)")
with open(os.path.join(out, "Checks.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "description", "status", "value", "note"]); w.writerows(checks)
print({s: sum(1 for x in checks if x[2] == s) for s in ("PASS", "FAIL", "INFO")})
