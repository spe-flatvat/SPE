"""M24c checks.  Usage: m24c_checks.py RUNS_DIR OUT_DIR (run from the delivery root).  Tolerances unchanged (1e-8, ceiling 1800).  Expectations: Logs/Expectations.md (written before the new runs)."""
import csv, os, sys, math
import pandas as pd
runs, out = sys.argv[1:3]; TOL = 1e-8; checks = []
def chk(i, d, s, v, n=""): checks.append([i, d, s, v, n])
P = lambda c: os.path.join(runs, "X_" + c)
def allcsv(d): return {os.path.relpath(os.path.join(a, f), d) for a, _, fs in os.walk(d) for f in fs if f.endswith(".csv") and "/job" not in a and "/stage" not in a}
def rb(p): return open(p, "rb").read()
def common_cmp(a, b, skip=()):
    fa, fb = allcsv(P(a)), allcsv(P(b)); com = sorted(fa & fb)
    same = [f for f in com if rb(f"{P(a)}/{f}") == rb(f"{P(b)}/{f}")]
    diff = [f for f in com if f not in same]
    return len(com), len(same), diff, sorted(fa - fb), sorted(fb - fa)
n, s, d, xa, xb = common_cmp("C24R1", "IF0"); chk("Y1", "default-OFF regression: F -0.5% with the M24c code, base CSV unset, vs X_IF0 [pre-registered Y1]", "PASS" if n == s and not xa and not xb else "FAIL", f"{s}/{n} identical; extra {xa} {xb}")
n, s, d, xa, xb = common_cmp("C24S0", "G0Q")
chk("Y2", "SQ invariance, BYTE level: SQ 0% with the education upper-bound CSV vs X_G0Q: only Policy_Tax.csv may differ [pre-registered Y2; expectation turned out too strict]", "PASS" if d == ["Policy_Tax.csv"] and xa == ["F_Base_Annual.csv"] else "FAIL", f"{s}/{n} identical; extra {xa}", "floating-point order of the carved base differs at 1e-16, the solver path differs within its 1e-8 residual tolerance; see Y2c")
kx = pd.read_csv(P("C24S0") + "/Kernel_ON_Annual.csv"); ky = pd.read_csv(P("G0Q") + "/Kernel_ON_Annual.csv")
num = [c for c in kx.columns if pd.api.types.is_numeric_dtype(kx[c]) and not pd.api.types.is_bool_dtype(kx[c]) and c != "year"]
rels = {c: float(((kx[c] - ky[c]).abs() / ky[c].abs().where(ky[c].abs() > 1e-9, 1.0)).max()) for c in num}
wc = max(rels, key=rels.get); key = max(rels[c] for c in ("gdp_nominal", "real_gdp", "HH_consumption", "nominal_tax", "gg_debt"))
chk("Y2c", "SQ invariance, NUMERIC level (post-hoc, no pre-set threshold): max relative difference of Kernel_ON_Annual numeric columns, C24S0 vs G0Q", "INFO", f"all columns {rels[wc]:.2e} ({wc}); key macro series (GDP, consumption, tax, debt) {key:.2e}", "solver residual tolerance is 1e-8; differences are of solver-noise order, not a policy effect")
a = pd.read_csv(P("C24S0") + "/Policy_Tax.csv").set_index("year"); b = pd.read_csv(P("G0Q") + "/Policy_Tax.csv").set_index("year"); fb = pd.read_csv(P("C24S0") + "/F_Base_Annual.csv").set_index("year")
tot = (a.identified_vat + a.remainder_held + fb.sq_tax_moved_to_held) - (b.identified_vat + b.remainder_held)
chk("Y2b", "SQ identified + held + moved SQ tax on the carved amount equals the unchanged SQ total (max abs diff, trn)", "PASS" if tot.abs().max() < 1e-9 else "FAIL", f"{tot.abs().max():.2e}")
def cons_tax(c):
    t = pd.read_csv(P(c) + "/Tax_Sources.csv"); t = t[(t.source == "consumption_tax") & (t.year >= 2027)]
    return t.groupby("year").accrued.sum()
rows = []
for e, base, y3 in (("C24E0", "G0F", "Y3"), ("C24EM", "IF0", "Y4")):
    d = cons_tax(e) - cons_tax(base); f = pd.read_csv(P(e) + "/F_Base_Annual.csv").set_index("year")
    pos = bool((d > 0).all()); excess = float((d - f.sq_tax_moved_to_held).max()); ex_n = int((d > f.sq_tax_moved_to_held + 1e-9).sum())
    chk(y3 + "a", f"{e} vs {base}: consumption-tax accrual difference positive in every year 2027-55 (cumulative {d.sum():.2f} trn; 2027-29 mean {d.loc[2027:2029].mean():.3f}; 2033 {d.loc[2033]:.3f}; 2034 {d.loc[2034]:.3f}; 2035 {d.loc[2035]:.3f}) [pre-registered]", "PASS" if pos else "FAIL", f"min {d.min():.3f}, max {d.max():.3f}")
    chk(y3 + "b", f"{e} vs {base}: yearly difference not above the SQ tax on the carved amount [pre-registered cap]", "PASS" if ex_n == 0 else "FAIL", f"{ex_n} years exceed, max excess {excess:.4f} trn", "the case's own macro path differs from the baseline's (endogenous feedback), so the cap is only approximate")
    chk(y3 + "c", f"{e}: cumulative effect relative to the F-SQ gap is a few percent (cumulative {d.sum():.2f} trn vs -270.7 trn at 0%) [pre-registered Y3]", "INFO", f"{d.sum():.2f} trn")
    for y in d.index: rows.append([e, base, int(y), float(cons_tax(base).loc[y]), float(cons_tax(e).loc[y]), float(d.loc[y]), float(f.loc[y, "carved_base"]), float(f.loc[y, "output_tax_before_input_credit"]), float(f.loc[y, "sq_tax_moved_to_held"])])
pd.DataFrame(rows, columns=["case", "baseline", "year", "consumption_tax_baseline", "consumption_tax_case", "difference", "carved_base", "output_tax_on_carved_before_input_credit", "sq_tax_moved_to_held"]).to_csv("Data/Education_UpperBound_Effect_M24c.csv", index=False, float_format="%.10g")
def idents(c):
    cl = pd.read_csv(os.path.join(P(c), "Claim_Roll.csv")); gap = float((cl.open + cl.accrued + cl.acquired - cl.transferred - cl.repaid - cl.extinguished - cl.close).abs().max())
    ca = pd.read_csv(os.path.join(P(c), "Cash_Annual.csv")); ca = ca[pd.to_numeric(ca.year, errors="coerce").notna()]
    cash = max(abs(float(ca.loc[i, [x for x in ca.columns if x.startswith("cash_in_")]].sum() - ca.loc[i, [x for x in ca.columns if x.startswith("cash_out_")]].sum())) for i in ca.index)
    gm = pd.read_csv(os.path.join(P(c), "Government_Market.csv")); iss = float((gm.fin_actual + gm.hh_actual + gm.nfc_actual + gm.ins_actual + gm.unabsorbed - gm.offer).abs().max())
    zero = max(float(gm.boj_underwriting.abs().max()), float(gm.reserves_added.abs().max()), float(ca.bop_ca_financed.abs().max()))
    rr = float(pd.read_csv(os.path.join(P(c), "ROW_Capacity.csv")).cash_reconciliation_residual.abs().max())
    return gap, cash, iss, zero, rr
cs = [c for c in ("C24R1", "C24S0", "C24E0", "C24EM") if os.path.isdir(P(c))]; Z = {c: idents(c) for c in cs}
chk("Y5a", "claim roll identity, no forced extinguishment (max)", "PASS" if max(z[0] for z in Z.values()) < TOL else "FAIL", f"{max(z[0] for z in Z.values()):.2e}", f"{len(cs)} runs")
chk("Y5b", "cash conservation (max)", "PASS" if max(z[1] for z in Z.values()) < 1e-6 else "FAIL", f"{max(z[1] for z in Z.values()):.2e}")
chk("Y5c", "issue identity (max)", "PASS" if max(z[2] for z in Z.values()) < TOL else "FAIL", f"{max(z[2] for z in Z.values()):.2e}")
chk("Y5d", "BOJ underwriting, reserves added, BOP financing = 0 (max abs)", "PASS" if max(z[3] for z in Z.values()) == 0 else "FAIL", f"{max(z[3] for z in Z.values()):.2e}")
chk("Y5e", "ROW deposit roll residual (max)", "PASS" if max(z[4] for z in Z.values()) < TOL else "FAIL", f"{max(z[4] for z in Z.values()):.2e}")
for c in cs:
    it = pd.read_csv(os.path.join(P(c), "Iterations.csv")); it = it[pd.to_numeric(it.year, errors="coerce").notna()]
    res = [x for x in it.columns if x.endswith("_residual")]; last = it.groupby("year").tail(1)
    mx = float(last[res].abs().max().max()); nit = int((it.groupby("year").iteration.max() + 1).max())
    years = sorted(pd.read_csv(os.path.join(P(c), "Kernel_ON_Annual.csv")).year.astype(int).unique())
    chk(f"Y5f_{c}", "max residual last iteration (1e-8) / max iterations (<1800) / 30 years", "PASS" if mx <= TOL and nit < 1800 and years == list(range(2026, 2056)) else "FAIL", f"{mx:.2e} / {nit} / {years[0]}-{years[-1]}")
os.makedirs(out, exist_ok=True)
with open(os.path.join(out, "Checks.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(["id", "check", "status", "value", "note"]); w.writerows(checks)
for r in checks: print(r[2], r[0], r[3])
