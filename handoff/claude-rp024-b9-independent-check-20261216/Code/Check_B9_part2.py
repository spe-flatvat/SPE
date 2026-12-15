"""Independent B9 check, part 2 (comparison, cumulative gaps, recovery, 63 cells, transcription, condition-A trace).
Does not import Run.py/Build.py. Usage: python3 -I Check_B9_part2.py B9_DIR B3_DIR REPO OUT_DIR
"""
import io, json, math, subprocess, sys
from pathlib import Path
import numpy as np
import pandas as pd

B9, B3D, REPO, OUT = (Path(a) for a in sys.argv[1:5])
RES = []


def rec(cid, name, status, detail="", maxdiff=None):
    RES.append(dict(id=cid, name=name, status=status, max_abs_diff=maxdiff, detail=detail))
    print(f"[{status}] {cid} {name} :: {detail}" + (f" (max {maxdiff:.3e})" if maxdiff is not None else ""))


def ok(cid, name, cond, detail="", maxdiff=None):
    rec(cid, name, "PASS" if cond else "FAIL", detail, maxdiff)


def blob_csv(commit, path):
    return pd.read_csv(io.BytesIO(subprocess.check_output(["git", "-C", str(REPO), "cat-file", "blob", f"{commit}:{path}"])))


KEYS = ["condition", "path", "risk_case", "policy", "year"]
SER = KEYS[:4]
FAM = [("C", "NEGATIVE_M05"), ("C", "BASE_1PCT"), ("A", "NEGATIVE_M05")]
ALL = pd.concat([pd.read_csv(B9 / f"Annual_B9_{c}_{p}.csv") for c, p in FAM], ignore_index=True)
CMP = pd.concat([pd.read_csv(B9 / f"B3_B9_Comparison_{c}_{p}.csv") for c, p in FAM], ignore_index=True)
B3 = pd.read_csv(B3D / "Annual_BASE.csv")
B3 = B3[B3.risk_case.isin(["BACKGROUND", "TAIWAN", "NANKAI", "COMPOUND"])].copy()
SS = pd.read_csv(B9 / "Series_Summary.csv")
CFGJ = json.loads((B9 / "Settings.json").read_text())
B8C = "754637a40389c55b383647100efda3cd79848ad5"
B8D = "handoff/rp024-b8-economic-fiscal-resilience-20261215"

# ---------- C1: B3_B9_Comparison transcription (b3_ = B3 fixed, b9_ = B9 Annual, diff = b9-b3) ----------
metrics = sorted({c[3:] for c in CMP.columns if c.startswith("b3_") and c[3:] != "converged" and f"b9_{c[3:]}" in CMP.columns})
usable = [m for m in metrics if m in B3.columns and m in ALL.columns]
M = CMP.merge(B3[KEYS + usable].rename(columns={m: "r3_" + m for m in usable}), on=KEYS, how="left").merge(ALL[KEYS + usable].rename(columns={m: "r9_" + m for m in usable}), on=KEYS, how="left")
w3 = w9 = wd = 0.0
miss = [m for m in metrics if m not in usable]
for m in usable:
    x3, r3, x9, r9 = M[f"b3_{m}"], M["r3_" + m], M[f"b9_{m}"], M["r9_" + m]
    w3 = max(w3, float(np.nanmax(np.abs(x3.values - r3.values))))
    w9 = max(w9, float(np.nanmax(np.abs(x9.values - r9.values))))
    wd = max(wd, float(np.nanmax(np.abs(M[f"b9_minus_b3_{m}"].values - (x9.values - x3.values)))))
    nan_mis = int((x3.isna() != r3.isna()).sum() + (x9.isna() != r9.isna()).sum())
    if nan_mis:
        miss.append(f"{m}:nan-mismatch {nan_mis}")
ok("C-01", "Comparison CSVs: b3_ columns equal B3 Annual_BASE; b9_ equal B9 Annual; diff = b9 - b3 (all keys/years/conditions)",
   max(w3, w9, wd) < 1e-9 and not [x for x in miss if ":" in x], f"{len(metrics)} metrics x {len(M)} rows; max b3 {w3:.2e}, b9 {w9:.2e}, diff {wd:.2e}; notes {miss}", max(w3, w9, wd))

# derived metrics (absent as raw columns in B3 Annual): recompute from B3 raw columns
B3d = B3.copy()
d26 = B3d[B3d.year == 2026].set_index(SER).implicit_gdp_deflator
B3d["price_index"] = [100 * a / d26[(c, p, r, pol)] for a, c, p, r, pol in zip(B3d.implicit_gdp_deflator, B3d.condition, B3d.path, B3d.risk_case, B3d.policy)]
B3d = B3d.sort_values(KEYS)
B3d["inflation_pct"] = B3d.groupby(SER).price_index.pct_change() * 100
B3d["household_real_resources"] = B3d.household_resource_nominal_trn / B3d.implicit_gdp_deflator
bgb = B3d[B3d.risk_case == "BACKGROUND"].set_index(["condition", "path", "policy", "year"]).real_gdp_trn
B3d["crisis_delta"] = B3d.real_gdp_trn.values - bgb.reindex(list(zip(B3d.condition, B3d.path, B3d.policy, B3d.year))).values
B3d["resource_room"] = np.nan
MM = CMP.merge(B3d[KEYS + ["price_index", "inflation_pct", "household_real_resources", "crisis_delta"]].rename(columns=lambda c: "d3_" + c if c not in KEYS else c), on=KEYS)
wder = {m: float(np.nanmax(np.abs(MM[f"b3_{m}"] - MM["d3_" + m]))) for m in ["price_index", "inflation_pct", "household_real_resources", "crisis_delta"]}
ok("C-01b", "Derived B3 columns in Comparison (price index, inflation %, household real resources, crisis delta) recomputed from B3 raw columns", max(wder.values()) < 1e-6, str(wder), max(wder.values()))
rec("C-01c", "resource_room: B3 column in Comparison (B3 raw column name differs)", "INFO", f"b3_resource_room present; raw B3 name check: {[c for c in B3.columns if 'room' in c]}")
ok("C-02", "Comparison rows = 1,080 (36 series x 30 years) all conditions", len(CMP) == 1080 and not CMP.duplicated(KEYS).any())

# ---------- C2: cumulative gaps ----------
def bg_gap(df, gdp="real_gdp_trn"):
    d = df[KEYS + [gdp]].copy()
    bg = d[d.risk_case == "BACKGROUND"].set_index(["condition", "path", "policy", "year"])[gdp]
    d["bg"] = [bg[(c, p, pol, y)] for c, p, pol, y in zip(d.condition, d.path, d.policy, d.year)]
    d["gap"] = d[gdp] - d["bg"]
    return d


g9, g3 = bg_gap(ALL), bg_gap(B3)
def cum(d):
    s = d.groupby(SER).agg(signed=("gap", "sum"), loss=("gap", lambda x: float((-x).clip(lower=0).sum())), g2055=("real_gdp_trn", "last"))
    return s
c9, c3 = cum(g9), cum(g3)
sb9 = SS[SS.model == "b9"].set_index(SER)
sb3 = SS[SS.model == "b3"].set_index(SER)
dd = max((c9.signed - sb9.cumulative_signed_gdp_gap.reindex(c9.index)).abs().max(), (c9.loss - sb9.cumulative_gdp_losses_only.reindex(c9.index)).abs().max(),
         (c3.signed - sb3.cumulative_signed_gdp_gap.reindex(c3.index)).abs().max(), (c3.loss - sb3.cumulative_gdp_losses_only.reindex(c3.index)).abs().max())
ok("C-03", "Cumulative signed GDP gap and losses-only gap: recomputed from Annual (crisis - same-model peacetime), B3 and B9, 36 series each", dd < 1e-6,
   "signed = sum(real GDP risk - real GDP peacetime); losses-only = sum(max(0, peacetime - risk)); 2026-2055", dd)
dd2 = max((sb9.cumulative_signed_gdp_gap_b9_minus_b3 - (c9.signed - c3.signed)).abs().max(), (sb9.cumulative_gdp_losses_only_b9_minus_b3 - (c9.loss - c3.loss)).abs().max(),
          (sb9.real_gdp_2055_b9_minus_b3 - (c9.g2055 - c3.g2055)).abs().max())
ok("C-04", "Difference of differences (B9-B3 of cumulative gaps, 2055 real GDP) re-aggregated", dd2 < 1e-6, "", dd2)
bgz = c9.loc[c9.index.get_level_values(2) == "BACKGROUND", ["signed", "loss"]].abs().max().max()
ok("C-05", "Peacetime series have zero cumulative gap (own-model peacetime control)", bgz < 1e-12, "", bgz)
# lower-level: B9 uses same-model peacetime, never B3 peacetime
alt = g9.copy()
bg3 = g3[g3.risk_case == "BACKGROUND"].set_index(["condition", "path", "policy", "year"]).real_gdp_trn
alt["bg_b3"] = [bg3[(c, p, pol, y)] for c, p, pol, y in zip(alt.condition, alt.path, alt.policy, alt.year)]
alt_signed = (alt.real_gdp_trn - alt.bg_b3)[alt.risk_case != "BACKGROUND"].groupby([alt.condition, alt.path, alt.risk_case, alt.policy]).sum()
rec("C-06", "Not mixing models: B9 risk vs B3 peacetime would give a different number (control)", "PASS" if (alt_signed.values != c9.signed[c9.index.get_level_values(2) != 'BACKGROUND'].reindex(alt_signed.index).values).any() else "INFO",
    f"max |own-peacetime - B3-peacetime| signed sum = {(alt_signed - c9.signed.reindex(alt_signed.index)).abs().max():.3f}")

# ---------- C3: recovery years ----------
def recovery(df, ratio_gdp=True):
    out = {}
    for k, a in df.groupby(SER):
        a = a.sort_values("year").reset_index(drop=True)
        if k[2] == "BACKGROUND":
            out[k] = (None,) * 5; continue
        start = 2028 if k[2] == "TAIWAN" else 2032
        yrs = a.year.values

        def first(mask, consecutive=1):
            for i in range(len(a)):
                if yrs[i] < start: continue
                if i + consecutive <= len(a) and mask[i:i + consecutive].all(): return int(yrs[i])
            return None
        phys = first((a.backlog_real_trn.values < 1e-9))
        gdp = first(a.gdp_ratio.values >= 0.99, 3)
        hh = first(a.household_ratio.values >= 0.99, 3)
        fis = first((a.uncovered_delta.values <= 0.01) & (a.pb_gap_ratio.values >= -0.01), 3)
        out[k] = (phys, gdp, hh, fis, start)
    return out


def with_ratios(df, with_cols):
    d = df.copy()
    bg = d[d.risk_case == "BACKGROUND"].set_index(["condition", "path", "policy", "year"])
    ix = list(zip(d.condition, d.path, d.policy, d.year))
    d["gdp_ratio"] = d.real_gdp_trn.values / bg.real_gdp_trn.reindex(ix).values
    d["household_ratio"] = d.household_real_resources.values / bg.household_real_resources.reindex(ix).values
    d["uncovered_delta"] = d.central_uncovered_need.values - bg.central_uncovered_need.reindex(ix).values
    d["pb_gap_ratio"] = (d.gg_pb.values - bg.gg_pb.reindex(ix).values) / bg.nominal_gdp_trn.reindex(ix).values
    return d


A9 = with_ratios(ALL, True)
# check my ratio construction reproduces B9 ratio columns
ok("R-00", "Independent ratios (GDP, household, uncovered delta, PB gap/nominal GDP) equal B9 Annual columns", max((A9.gdp_ratio - ALL.gdp_ratio).abs().max(), (A9.household_ratio - ALL.household_ratio).abs().max(),
   (A9.uncovered_delta - ALL.uncovered_delta).abs().max(), (A9.pb_gap_ratio - ALL.pb_gap_ratio).abs().max()) < 1e-9,
   "", max((A9.gdp_ratio - ALL.gdp_ratio).abs().max(), (A9.pb_gap_ratio - ALL.pb_gap_ratio).abs().max()))
r9 = recovery(A9, True)
rows = []
bad = 0
for k, v in r9.items():
    if k[2] == "BACKGROUND": continue
    s = sb9.loc[k]
    for name, mine, col in zip(["physical", "gdp", "household", "fiscal"], v[:4], ["physical_clear_year", "gdp_recovery_year", "household_recovery_year", "fiscal_flow_recovery_year"]):
        theirs = None if pd.isna(s[col]) else int(s[col])
        match = mine == theirs
        bad += (not match)
        rows.append(dict(model="b9", condition=k[0], path=k[1], risk_case=k[2], policy=k[3], kind=name, independent=mine, summary=theirs, match=match))
    ev = None if pd.isna(s.first_recovery_evaluation_year) else int(s.first_recovery_evaluation_year)
    bad += ev != v[4]
ok("R-01", "Recovery years (physical <1e-9; GDP & household >=99% x3 consecutive; fiscal uncovered<=+0.01 and PB gap >=-1% x3), B9 27 crisis series x 4 types", bad == 0,
   f"mismatches {bad} of {len(rows)}; evaluation start Taiwan 2028, Nankai/Compound 2032 confirmed")
# B3 recovery
A3 = with_ratios(B3d, True)
r3 = recovery(A3, True)
rows3 = []
bad3 = 0
for k, v in r3.items():
    if k[2] == "BACKGROUND": continue
    s = sb3.loc[k]
    for name, mine, col in zip(["physical", "gdp", "household", "fiscal"], v[:4], ["physical_clear_year", "gdp_recovery_year", "household_recovery_year", "fiscal_flow_recovery_year"]):
        theirs = None if pd.isna(s[col]) else int(s[col])
        bad3 += mine != theirs
        rows3.append(dict(model="b3", condition=k[0], path=k[1], risk_case=k[2], policy=k[3], kind=name, independent=mine, summary=theirs, match=mine == theirs))
rec("R-02", "Recovery years for B3 columns of Series_Summary recomputed from B3 Annual", "PASS" if bad3 == 0 else "FAIL", f"mismatches {bad3} of {len(rows3)}")
pd.DataFrame(rows + rows3).to_csv(OUT / "Recovery_Recompute.csv", index=False)
# categories: not reached vs not applicable
cat = []
for k, v in r9.items():
    if k[2] == "BACKGROUND":
        cat.append(("peacetime-not-applicable", k)); continue
    for x in v[:4]:
        cat.append(("recovered" if x is not None else "not reached by 2055", k))
cc = pd.Series([c[0] for c in cat]).value_counts().to_dict()
rec("R-03", "Distinction: peacetime not applicable / not reached within period / evaluation start 2028 vs 2032", "PASS" if (SS[(SS.model == "b9") & (SS.risk_case == "BACKGROUND")][["physical_clear_year", "gdp_recovery_year", "household_recovery_year", "fiscal_flow_recovery_year"]].isna().all().all()) else "FAIL", f"counts {cc}")

# ---------- C4: 63 cells ----------
x = CMP.copy()
rk = x.risk_case != "BACKGROUND"
tolc = {}
for tol in (0.0, 1e-9, 1e-6):
    f1 = (x.crisis_gap_difference > tol) & (x.background_absolute_change < -tol) & rk
    f2 = f1 & (x.crisis_absolute_change <= tol)
    tolc[tol] = (int(f1.sum()), int(f2.sum()))
# independent definition from raw values
def idx(df): return df.set_index(KEYS).real_gdp_trn
i9, i3 = idx(ALL), idx(B3)
bgk = lambda d, r: d.xs("BACKGROUND", level=2)
G = pd.DataFrame({"r9": i9, "r3": i3})
bg = G.xs("BACKGROUND", level="risk_case")
Gi = G.reset_index()
bgj = bg.reset_index().rename(columns={"r9": "bg9", "r3": "bg3"})
Gi = Gi[Gi.risk_case != "BACKGROUND"].merge(bgj, on=["condition", "path", "policy", "year"])
Gi["gap9"] = Gi.r9 - Gi.bg9; Gi["gap3"] = Gi.r3 - Gi.bg3
Gi["gapdiff"] = Gi.gap9 - Gi.gap3; Gi["bgchg"] = Gi.bg9 - Gi.bg3; Gi["crchg"] = Gi.r9 - Gi.r3
res = {}
for tol in (0.0, 1e-9, 1e-6):
    f1 = (Gi.gapdiff > tol) & (Gi.bgchg < -tol)
    f2 = f1 & (Gi.crchg <= tol)
    res[tol] = (int(f1.sum()), int(f2.sum()))
flag_col = CMP.gap_improves_without_absolute_crisis_improvement.astype(str).str.lower().eq("true")
res_file = int(flag_col.sum())
fl = Gi[(Gi.gapdiff > 1e-9) & (Gi.bgchg < -1e-9) & (Gi.crchg <= 1e-9)]
file_keys = set(map(tuple, CMP[flag_col][KEYS].values.tolist()))
my_keys = set(map(tuple, fl[KEYS].values.tolist()))
ok("W-01", "63 year-cells: peacetime improves? definition = (B9-B3 gap>0) & (peacetime falls) & (crisis absolute level not improved); recounted independently",
   len(my_keys) == 63 and my_keys == file_keys and res_file == 63,
   f"independent count by tolerance {res}; file flag {res_file}; key sets equal {my_keys == file_keys}; (gap>tol, bg<-tol, crisis<=tol)")
fl.to_csv(OUT / "Apparent_Improvement_63_Recount.csv", index=False)
byk = fl.groupby(["condition", "path", "risk_case", "policy"]).size().to_dict()
rec("W-02", "Distribution of the 63 cells by series", "INFO", json.dumps({"/".join(k): v for k, v in byk.items()}, ensure_ascii=False))
# crisis_gap_difference sign convention
cg = (Gi.set_index(KEYS).gapdiff - CMP.set_index(KEYS).crisis_gap_difference.reindex(Gi.set_index(KEYS).index)).abs().max()
ok("W-03", "crisis_gap_difference = (B9 crisis - B9 peacetime) - (B3 crisis - B3 peacetime), background_absolute_change, crisis_absolute_change recomputed", cg < 1e-9, "", cg)

# ---------- C5: representative transcription ----------
RC = pd.read_csv(B9 / "Representative_Comparison.csv")
b8a = blob_csv(B8C, f"{B8D}/Annual_Comparison.csv")
mm = sorted({c[3:] for c in RC.columns if c.startswith("b3_")})
mx = {}
for m in mm:
    for mod in ("b3", "b4", "b5", "b6", "b7", "b8"):
        col = f"{mod}_{m}"
        if col in RC.columns and col in b8a.columns:
            a = RC.set_index(KEYS)[col]; b = b8a.set_index(KEYS)[col]
            jj = pd.concat([a, b], axis=1, join="inner")
            if jj.dtypes.iloc[0] == bool or jj.dtypes.iloc[0] == object:
                d = float((jj.iloc[:, 0].astype(str) != jj.iloc[:, 1].astype(str)).sum())
            else:
                d = float(np.nanmax(np.abs(jj.iloc[:, 0] - jj.iloc[:, 1]))) if len(jj) else np.nan
                nanm = int((jj.iloc[:, 0].isna() != jj.iloc[:, 1].isna()).sum())
                d = max(d, nanm)
            mx[col] = (d, len(jj))
        else:
            mx[col] = ("absent-in-B8-file" if col in RC.columns else "absent", 0)
numeric = {k: v for k, v in mx.items() if isinstance(v[0], float)}
absent = sorted(k for k, v in mx.items() if not isinstance(v[0], float))
wr = max(v[0] for v in numeric.values())
n9 = len({k[:4] for k in map(tuple, RC[KEYS].values.tolist())})
b3n = [v[0] for k, v in numeric.items() if k.startswith("b3_")]
bn = [v[0] for k, v in numeric.items() if not k.startswith("b3_")]
ok("T-01", "Representative_Comparison B4..B8 columns equal B8 fixed Annual_Comparison cell by cell (b3_ columns: 1e-8 allowance for B3 11-decimal rounding)",
   max(bn) < 1e-9 and max(b3n) < 1e-8,
   f"{len(numeric)} columns compared; max diff b4-b8 columns {max(bn):.2e}, b3 columns {max(b3n):.2e}; absent in B8 file: {absent[:12]}", max(max(bn), max(b3n)))
# B3 columns vs B3 fixed annual
b3cols = {c[3:]: c for c in RC.columns if c.startswith("b3_")}
w = 0
for m, col in b3cols.items():
    if m in B3.columns and m != "converged":
        jj = pd.concat([RC.set_index(KEYS)[col], B3.set_index(KEYS)[m]], axis=1, join="inner")
        w = max(w, float(np.nanmax(np.abs(jj.iloc[:, 0] - jj.iloc[:, 1]))))
ok("T-02", "Representative b3_ columns equal B3 fixed Annual_BASE", w < 1e-9, "", w)
# B8 replay vs B9 annual
sel = ["real_gdp_trn", "nominal_gdp_trn", "consumption_real_trn", "investment_real_trn", "gg_pb", "central_debt", "central_uncovered_need", "backlog_real_trn"]
mxr = {}
rcs = RC.set_index(KEYS)
a9 = ALL.set_index(KEYS)
for m in sel:
    jj = pd.concat([rcs[f"b8_{m}"], a9[m]], axis=1, join="inner")
    mxr[m] = (float(np.nanmax(np.abs(jj.iloc[:, 0] - jj.iloc[:, 1]))), len(jj))
rnum = [v[0] for v in mxr.values()]
ok("T-03", "B9 replay of the B8 representative 9 series (270 year-rows): B9 Annual vs B8 value, indicators 8 listed", max(rnum) < 1e-9, f"max by indicator {mxr}", max(rnum))
# remaining 27: new
ok("T-04", "Remaining 27 series are outside B8 representative set (new series)", len(a9.index.droplevel(4).unique()) - n9 == 27, f"representative {n9}, total {len(a9.index.droplevel(4).unique())}")
# B8 sensitivity transcription
SB = pd.read_csv(B9 / "B8_Representative_Sensitivity.csv")
SBr = blob_csv(B8C, f"{B8D}/Sensitivity.csv")
cols = [c for c in SB.columns if c in SBr.columns and c not in KEYS]
jj = SB.merge(SBr, on=KEYS, suffixes=("", "_o"), how="left")
wd = 0
for c in cols:
    if SB[c].dtype == bool or SB[c].dtype == object:
        wd = max(wd, int((jj[c].astype(str) != jj[c + "_o"].astype(str)).sum()))
    else:
        wd = max(wd, float(np.nanmax(np.abs(jj[c] - jj[c + "_o"]))))
ok("T-05", "B8 ECON / HALF sensitivity fixed values transcription (B9 file vs B8 Sensitivity.csv)", wd < 1e-9 and jj[cols[0] + "_o"].notna().all(), f"{len(SB)} rows, {len(cols)} columns, max diff {wd}", float(wd))
# ECON/HALF vs ON relation: half_minus_on
d1 = (SB.half_exposure - SB.b8 - SB.half_minus_on).abs().max()
d2 = (SB.b8 - SB.economic_only - (SB.economic_step + SB.fiscal_regime_step)).abs().max() if (SB.economic_step + SB.fiscal_regime_step).notna().all() else float("nan")
ok("T-06", "Sensitivity internal identities: half_minus_on = half - on", d1 < 1e-9, "", d1)
rec("T-07", "Sensitivity step split economic_step + fiscal_regime_step vs b8 - b7", "INFO", f"max |(b8-b7) - (econ_step+fiscal_step)| = {((SB.b8-SB.b7)-(SB.economic_step+SB.fiscal_regime_step)).abs().max():.3e}; max |econ_step-(econ-b7)| = {((SB.economic_only-SB.b7)-SB.economic_step).abs().max():.3e}; max |fiscal_step-(b8-econ)| = {((SB.b8-SB.economic_only)-SB.fiscal_regime_step).abs().max():.3e}")

# ---------- C6: condition A trace and ledger identities ----------
L = pd.concat([pd.read_csv(B9 / f"Dynamics_Ledger_{c}_{p}.csv") for c, p in FAM], ignore_index=True)
Lm = L.merge(ALL[KEYS + ["direct_price_shock_pp", "implicit_gdp_deflator", "real_gdp_trn", "nominal_gdp_trn"]], on=KEYS, suffixes=("", "_a"))
Lm = Lm.sort_values(KEYS)
dec = (Lm.b5_b7_log_inflation - (Lm.b5_b7_base_log_inflation + Lm.b5_b7_inherited_crisis_log_inflation + Lm.b5_b7_persistence_log_inflation + Lm.b5_b7_demand_log_inflation + Lm.b5_b7_cost_log_inflation))
ok("A-01", "Inflation decomposition: log inflation = base + inherited-crisis + persistence + demand + cost (each term once)", dec.abs().max() < 1e-9, "all 1,080 rows", float(dec.abs().max()))
steps = []
for k, a in Lm.groupby(SER):
    a = a.sort_values("year")
    base = a.b5_b7_base_deflator.values; adj = a.b5_b7_adjusted_deflator.values
    steps.append((np.abs(np.log(base[1:] / base[:-1]) - (a.b5_b7_base_log_inflation.values[1:] + a.b5_b7_inherited_crisis_log_inflation.values[1:])).max(),
                  np.abs(np.log(adj[1:] / adj[:-1]) - a.b5_b7_log_inflation.values[1:]).max()))
st = np.array(steps)
ok("A-02", "Base deflator path carries base+inherited growth only (wedge not carried into next-year base: no double accumulation); adjusted deflator = last adjusted x exp(log inflation)", st.max() < 1e-9, "", float(st.max()))
# pre-/post-correction separation: core_real vs unadjusted
pre_post = (Lm.b5_b6_core_real - Lm.b5_b6_unadjusted_core * Lm.b5_b6_labor_factor ** 0.65).abs().max()
ok("A-03", "Post-correction core is derived from the pre-correction core only once (labor factor^0.65); the pre-correction value is kept in its own column", pre_post < 1e-8, "", float(pre_post))
# A peacetime inherited residual vs direct shock
bgA = Lm[(Lm.condition == "A") & (Lm.risk_case == "BACKGROUND")]
bgC = Lm[(Lm.condition == "C") & (Lm.risk_case == "BACKGROUND")]
rec("A-04", "A peacetime: inherited-crisis price term is nonzero while direct shock = 0 (old-core residual, not a crisis shock)", "PASS" if (bgA.direct_price_shock_pp.abs().max() == 0 and bgA.b5_b7_inherited_crisis_log_inflation.abs().max() > 1e-6) else "FAIL",
    f"A peacetime inherited term max |x| {bgA.b5_b7_inherited_crisis_log_inflation.abs().max():.3e}, mean {bgA.b5_b7_inherited_crisis_log_inflation.mean():.3e}; direct shock max {bgA.direct_price_shock_pp.abs().max()}")
ok("A-05", "C paths: inherited-crisis price term ~0 in peacetime (no side effect of the A compatibility step on C)", bgC.b5_b7_inherited_crisis_log_inflation.abs().max() < 1e-12, "", float(bgC.b5_b7_inherited_crisis_log_inflation.abs().max()))
# crisis: inherited minus A-peacetime residual vs direct shock
cr = Lm[Lm.risk_case != "BACKGROUND"].copy()
ref = bgA.set_index(["policy", "year"]).b5_b7_inherited_crisis_log_inflation
cr["resid_A"] = [ref.get((p, y), np.nan) if c == "A" else 0.0 for c, p, y in zip(cr.condition, cr.policy, cr.year)]
cr["excess"] = cr.b5_b7_inherited_crisis_log_inflation - cr.resid_A
cr["direct_log"] = cr.direct_price_shock_pp / 100.0
dX = (cr.excess - cr.direct_log)
sh = cr.direct_price_shock_pp != 0
rec("A-06", "Crisis rows: inherited price term minus A peacetime residual vs direct shock (pp/100): shock years carry the shock; other years carry only a small old-core pressure term",
    "INFO", f"shock rows {int(sh.sum())}: max |excess - shock/100| = {dX[sh].abs().max():.3e} (old-core response added in the shock year); non-shock rows: max |excess| = {dX[~sh].abs().max():.3e} (C rows {dX[(~sh)&(cr.condition=='C')].abs().max():.3e}, A rows {dX[(~sh)&(cr.condition=='A')].abs().max():.3e})", float(dX.abs().max()))
trace = Lm[Lm.condition == "A"][KEYS + ["b5_b6_unadjusted_core", "b5_b6_core_real", "b5_b6_labor_factor", "b5_b7_base_deflator", "b5_b7_adjusted_deflator", "b5_b7_base_log_inflation", "b5_b7_inherited_crisis_log_inflation", "direct_price_shock_pp", "b5_b7_log_wedge", "implicit_gdp_deflator", "real_gdp_trn", "nominal_gdp_trn"]]
trace = trace.merge(cr[KEYS + ["resid_A", "excess", "direct_log"]], on=KEYS, how="left")
trace.to_csv(OUT / "Trace_ConditionA_Compat.csv", index=False)
# renewal reference uses same-path SQ core
CORE = pd.read_csv(B9 / "SQ_Core_Reference.csv")
sqA = ALL[(ALL.condition == "A") & (ALL.policy == "SQ") & (ALL.risk_case == "BACKGROUND")].sort_values("year")
# SQ_Core_Reference definition: compare to SQ BACKGROUND core (b5_b6_core_real) in the corresponding path
cmpc = []
for (c, p), a in Lm[(Lm.policy == "SQ") & (Lm.risk_case == "BACKGROUND")].groupby(["condition", "path"]):
    ref = CORE[(CORE.condition == c) & (CORE.path == p)].sort_values("year")
    cmpc.append(((c, p), float(np.abs(a.sort_values("year").b5_b6_unadjusted_core.values - ref.core_real_SQ.values).max()),
                 float(np.abs(a.sort_values("year").b5_b6_core_real.values - ref.core_real_SQ.values).max())))
ok("A-07", "Capital-renewal reference core (SQ_Core_Reference) equals this path's SQ peacetime pre-correction (native) core, per path (A uses A-path SQ core); adjusted core differs only where B6 labor factor<1 (C/BASE_1PCT)", max(c[1] for c in cmpc) < 1e-8, f"{cmpc}", max(c[1] for c in cmpc))
ok("A-08", "A condition core reference differs from C (same-path reference, not C's)", float(np.abs(CORE[(CORE.condition == 'A')].core_real_SQ.values - CORE[(CORE.condition == 'C') & (CORE.path == 'NEGATIVE_M05')].core_real_SQ.values).max()) > 1e-3,
   f"max |A - C(NEG)| = {np.abs(CORE[(CORE.condition == 'A')].core_real_SQ.values - CORE[(CORE.condition == 'C') & (CORE.path == 'NEGATIVE_M05')].core_real_SQ.values).max():.3f}")

pd.DataFrame(RES).to_csv(OUT / "Checks_B9_part2.csv", index=False)
json.dump(RES, open(OUT / "Checks_B9_part2.json", "w"), ensure_ascii=False, indent=1, default=str)
print("part2 done:", pd.Series([r["status"] for r in RES]).value_counts().to_dict())
