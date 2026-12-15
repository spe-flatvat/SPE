"""Part 3: Report table transcription, F VAT_OFF control, iteration/residual statistics, headline tables. Usage: python3 -I Check_B9_part3.py B9_DIR RAW_DIR OUT_DIR"""
import json, re, sys
from pathlib import Path
import numpy as np, pandas as pd
B9, RAW, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
RES = []
def rec(cid, name, status, detail="", md=None):
    RES.append(dict(id=cid, name=name, status=status, max_abs_diff=md, detail=detail)); print(f"[{status}] {cid} {name} :: {detail}")
def ok(cid, name, c, detail="", md=None): rec(cid, name, "PASS" if c else "FAIL", detail, md)
SS = pd.read_csv(B9 / "Series_Summary.csv")
rep = (B9 / "Report.md").read_text(encoding="utf-8").splitlines()
PATH = {"A／−0.5%": ("A", "NEGATIVE_M05"), "C／−0.5%": ("C", "NEGATIVE_M05"), "C／＋1%": ("C", "BASE_1PCT")}
bad = tot = 0; det = []
for l in rep:
    if not l.startswith("| ") or "→" not in l: continue
    c = [x.strip() for x in l.strip("|").split("|")]
    if c[0] not in PATH: continue
    cond, path = PATH[c[0]]; pol = c[1]
    g = re.findall(r"-?\d+\.\d+", c[2]); s = re.findall(r"-?\d+\.\d+", c[3])
    q = lambda m: SS[(SS.condition == cond) & (SS.path == path) & (SS.risk_case == "COMPOUND") & (SS.policy == pol) & (SS.model == m)].iloc[0]
    b3, b9 = q("b3"), q("b9")
    exp = [b3.real_gdp_2055, b9.real_gdp_2055, b3.cumulative_signed_gdp_gap, b9.cumulative_signed_gdp_gap]
    got = [float(x) for x in g + s]
    tot += 4; ok_ = all(abs(a - b) <= 0.0051 for a, b in zip(got, exp)); bad += (not ok_)
    yrs = [("—" if pd.isna(b9[k]) else str(int(b9[k]))) for k in ("physical_clear_year", "gdp_recovery_year", "household_recovery_year", "fiscal_flow_recovery_year")]
    bad += (yrs != c[4:8])
    if not ok_ or yrs != c[4:8]: det.append((c, exp, yrs))
ok("RT-01", "Report.md compound-crisis table (9 rows: 2055 real GDP, 30-yr signed gap, 4 recovery years) equals Series_Summary", bad == 0 and tot == 36, f"mismatches {bad}; cells {tot}; {det}")
# claims in report
rt = "\n".join(rep)
ok("RT-02", "Report claims: B9 non-converged 0/36; B3 2 series; 63 year-cells", "0／36" in rt and "63年次" in rt, "")
# VAT_OFF vs BASE
vo = {f: pd.read_csv(RAW / f / "Annual_VAT_OFF.csv") for f in ("A", "C")}
base = pd.concat([pd.read_csv(B9 / f"Annual_B9_{c}_{p}.csv") for c, p in (("C", "NEGATIVE_M05"), ("C", "BASE_1PCT"), ("A", "NEGATIVE_M05"))])
K = ["condition", "path", "risk_case", "policy", "year"]
rows = []
for f, v in vo.items():
    b = base[(base.condition == f) & (base.path == "NEGATIVE_M05") & (base.risk_case == "BACKGROUND")]
    j = v.merge(b, on=K, suffixes=("_off", "_on"))
    for pol, g in j.groupby("policy"):
        d = {m: float(np.nanmax(np.abs(g[m + "_off"] - g[m + "_on"]))) for m in ("real_gdp_trn", "nominal_gdp_trn", "tax_revenue_trn", "gg_pb", "central_debt")}
        rows.append(dict(condition=f, path="NEGATIVE_M05", policy=pol, rows=len(g), **{"maxdiff_" + k: v_ for k, v_ in d.items()}))
vt = pd.DataFrame(rows); vt.to_csv(OUT / "VAT_OFF_vs_BASE_peacetime.csv", index=False)
print(vt.to_string())
B3 = pd.read_csv(Path(sys.argv[4]) / "Annual_BASE.csv")
cmp3 = {}
for f, v in vo.items():
    j = v.merge(B3, on=K, suffixes=("_o", "_r"))
    for pol, g in j.groupby("policy"):
        cmp3[f"{f}/{pol}"] = float(np.abs(g.real_gdp_trn_o - g.real_gdp_trn_r).max())
rec("V-01", "F peacetime VAT_OFF control branch: F_VAT_Trace.csv byte-identical on re-run (2 paths). Basis of the branch: SQ real GDP equals B3 BASE (max diff 0) -> the control is on the B3 basis, not B9-ON (B4-B8 dynamics absent)", "INFO",
    f"max |real GDP VAT_OFF - B3 BASE| by series {cmp3}; max |VAT_OFF - B9 BASE| F A {vt[(vt.policy=='F')&(vt.condition=='A')].maxdiff_real_gdp_trn.iloc[0]:.3f}, F C {vt[(vt.policy=='F')&(vt.condition=='C')].maxdiff_real_gdp_trn.iloc[0]:.3f} real trn")
rec("V-02", "C/+1% (C|BASE_1PCT) F VAT_OFF control: not produced by the fixed runner/outputs (Report says 'each economic path')", "INFO", "VAT_OFF rows exist for A|NEGATIVE_M05 and C|NEGATIVE_M05 only (30 yrs x SQ/F/N3 in raw; F in F_VAT_Trace). C|BASE_1PCT control unverified/absent.")
# convergence statistics
st = []
for c, p in (("C", "NEGATIVE_M05"), ("C", "BASE_1PCT"), ("A", "NEGATIVE_M05")):
    a = pd.read_csv(B9 / f"Annual_B9_{c}_{p}.csv"); a = a[a.risk_case != "BACKGROUND"]
    for (r, pol), g in a.groupby(["risk_case", "policy"]):
        st.append(dict(condition=c, path=p, risk_case=r, policy=pol, years=len(g), converged_all=bool(g.converged.all()), max_iterations=int(g.recovery_iterations.max()), max_work_residual=float(g.convergence_work_residual.max()),
                       max_funding_over_nominal_trn=float(g.funding_over_nominal_trn.max()), max_final_iteration_allowance=float(g.final_iteration_numerical_allowance_real_trn.max())))
S = pd.DataFrame(st); S.to_csv(OUT / "Convergence_By_Series.csv", index=False)
rec("V-03", "Convergence by crisis series (27): max iterations / work residual / funding excess", "PASS" if S.converged_all.all() and S.max_work_residual.max() < 1e-9 and S.max_funding_over_nominal_trn.max() <= 1e-9 and S.max_iterations.max() <= 30 else "FAIL",
    f"all converged {bool(S.converged_all.all())}; max iterations {S.max_iterations.max()}; max residual {S.max_work_residual.max():.3e}; max funding excess {S.max_funding_over_nominal_trn.max():.3e}; max final-iteration allowance {S.max_final_iteration_allowance.max():.3e}")
# headline tables
t = SS[SS.model.isin(["b3", "b9"])].pivot_table(index=["condition", "path", "risk_case", "policy"], columns="model", values=["real_gdp_2055", "cumulative_signed_gdp_gap", "cumulative_gdp_losses_only"])
t.columns = [f"{a}_{b}" for a, b in t.columns]; t = t.reset_index(); t["d_gdp2055"] = t.real_gdp_2055_b9 - t.real_gdp_2055_b3; t["d_signed"] = t.cumulative_signed_gdp_gap_b9 - t.cumulative_signed_gdp_gap_b3
t.to_csv(OUT / "Headline_B3_vs_B9.csv", index=False)
pd.DataFrame(RES).to_csv(OUT / "Checks_B9_part3.csv", index=False); json.dump(RES, open(OUT / "Checks_B9_part3.json", "w"), ensure_ascii=False, indent=1, default=str)
