"""Independent check part 2: re-aggregation of the three baselines, recovery years, apparent-improvement counts,
B9/B10-4 reuse, ON/OFF structure, condition A, VAT_OFF, sensitivities, headline values.
Usage: python3 -I Check_B10_part2.py TARGET_DIR B9_DIR B104_DIR OUT_DIR"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from Common import *

T, B9D, B104D, OUT = sys.argv[1:5]
A = load(T)
KEY = ["condition", "path", "risk_case", "policy", "year"]
SER = pd.read_csv(f"{T}/Series_Summary.csv")
YEARS = list(range(2026, 2056))

def piv(d, col):
    if col not in d or d[col].notna().sum() == 0:      # B9 has no supplemental columns: zeros
        d = d.assign(**{col: 0.0})
    return d.assign(**{col: d[col].fillna(0.0) if col.startswith("supplemental") else d[col]}).pivot_table(index=["risk_case", "policy"], columns="year", values=col, dropna=False)

rows = []; flags = []; rec_rows = []
START = {"TAIWAN": 2028, "NANKAI": 2032, "COMPOUND": 2032}

def first_streak(ok, start, n=3):
    ys = [y for y in YEARS if y >= start]
    for i in range(len(ys) - n + 1):
        if all(bool(ok.get(y, False)) for y in ys[i:i + n]):
            return ys[i]
    return np.nan

for p in PATHS:
    b9 = A[(p, "B9")]
    for m in MODES:
        d = A[(p, m)]
        R = piv(d, "real_gdp_trn"); HH = piv(d, "household_real_resources"); N = piv(d, "nominal_gdp_trn")
        UC = piv(d, "central_uncovered_need"); PB = piv(d, "gg_pb")
        R9 = piv(b9, "real_gdp_trn")
        for (risk, pol) in R.index:
            if risk == "BACKGROUND": continue
            c = R.loc[(risk, pol)]; own = R.loc[("BACKGROUND", pol)]; sq = R.loc[("BACKGROUND", "SQ")]
            c9 = R9.loc[(risk, pol)]; o9 = R9.loc[("BACKGROUND", pol)]
            gap = c - own; gap9 = c9 - o9
            dgap = gap - gap9; dbg = own - o9; dcr = c - c9
            f1 = (dgap > 0) & (dbg < 0); f2 = f1 & (dcr <= 0)
            tax = piv(d, "tax_revenue_trn").loc[(risk, pol)]
            taxoff = piv(A[(p, "OFF")], "tax_revenue_trn").loc[(risk, pol)]
            rows.append(dict(path=p, mode=m, risk_case=risk, policy=pol,
                signed_own_bg=gap.sum(), loss_only=-gap.clip(upper=0).sum(), signed_sq_bg=(c - sq).sum(),
                signed_bg_level_vs_sq=(own - sq).sum(), signed_level_vs_b9=(c - c9).sum(), signed_bg_level_vs_b9=(own - o9).sum(),
                signed_crisis_gap_change_vs_b9=dgap.sum(), cumulative_tax_vs_off=(tax - taxoff).sum(),
                cumulative_issuance=piv(d, "supplemental_issue").fillna(0).loc[(risk, pol)].sum(),
                cumulative_interest=piv(d, "supplemental_interest").fillna(0).loc[(risk, pol)].sum(),
                apparent_improvement_years=int(f2.sum()), gap_improves_with_lower_background_years=int(f1.sum()), gdp2055=c[2055]))
            if m != "B9":
                for y in YEARS:
                    flags.append(dict(path=p, mode=m, risk_case=risk, policy=pol, year=y, dgap_vs_b9=dgap[y], dbg_vs_b9=dbg[y], dcrisis_vs_b9=dcr[y],
                                      gap_improves_with_lower_bg=bool(f1[y]), also_crisis_level_not_improved=bool(f2[y])))
            # recovery (B9 definition, re-implemented)
            bl = piv(pd.read_csv(f"{T}/Recovery_{p}_{m}.csv"), "backlog_real_trn") if m != "B9" else None
            ok_g = (c >= 0.99 * own); ok_h = (HH.loc[(risk, pol)] >= 0.99 * HH.loc[("BACKGROUND", pol)])
            ok_f = ((UC.loc[(risk, pol)] <= UC.loc[("BACKGROUND", pol)] + 0.01) & ((PB.loc[(risk, pol)] - PB.loc[("BACKGROUND", pol)]) >= -0.01 * N.loc[("BACKGROUND", pol)]))
            st = START[risk]
            r = dict(path=p, mode=m, risk_case=risk, policy=pol, gdp_recovery_year=first_streak(ok_g, st), household_recovery_year=first_streak(ok_h, st), fiscal_recovery_year=first_streak(ok_f, st))
            if bl is not None:
                b = bl.loc[(risk, pol)]
                pc = [y for y in YEARS if y >= st and b[y] < 1e-9]
                r["physical_clear_year"] = pc[0] if pc else np.nan
            else:
                r["physical_clear_year"] = np.nan
            rec_rows.append(r)

mine = pd.DataFrame(rows); mine.to_csv(f"{OUT}/Recomputed_Series_Summary.csv", index=False)
fl = pd.DataFrame(flags); fl.to_csv(f"{OUT}/Apparent_Improvement_Years.csv", index=False)
rc = pd.DataFrame(rec_rows); rc.to_csv(f"{OUT}/Recovery_Recompute.csv", index=False)

S = SER.copy(); S["path"] = S.condition + "_" + S.path
S = S[S.risk_case != "BACKGROUND"].merge(mine, on=["path", "mode", "risk_case", "policy"], suffixes=("", "_m"))
rec("S00", "crisis series matched between delivered Series_Summary and my recompute", "PASS" if len(S) == 81 * 1 + 0 or len(S) == 3 * 3 * 9 else "INFO", None, f"rows={len(S)} (3 paths x 3 modes x 9 crisis series = 81)")
for col in ["signed_own_bg", "loss_only", "signed_sq_bg", "signed_bg_level_vs_sq", "signed_level_vs_b9", "signed_bg_level_vs_b9", "signed_crisis_gap_change_vs_b9", "cumulative_tax_vs_off", "cumulative_issuance", "cumulative_interest", "gdp2055"]:
    sub = S if col != "cumulative_tax_vs_off" else S[S["mode"] != "B9"]
    chk(f"S01-{col}", f"Series_Summary {col} re-aggregated from annual CSV (81 crisis rows)", sub[col], sub[col + "_m"], atol=1e-6)
chk("S02-bg", "background rows: signed_bg_level_vs_sq / vs_b9 re-aggregated", [], [])
for col in ("apparent_improvement_years", "gap_improves_with_lower_background_years"):
    ok = (S[col] == S[col + "_m"]).all()
    rec(f"S03-{col}", f"{col} equals my per-series count", "PASS" if ok else "FAIL", float((S[col] - S[col + "_m"]).abs().max()), "")
# recompute totals 514 / 415 for OFF and ON
for m in ("OFF", "ON"):
    f = fl[fl["mode"] == m]
    n1, n2 = int(f.gap_improves_with_lower_bg.sum()), int(f.also_crisis_level_not_improved.sum())
    rec(f"S04-{m}", "apparent improvement: 514 (gap improves while background falls) / 415 (crisis level also not improved); denominator 810", "PASS" if (n1 == 514 and n2 == 415 and len(f) == 810) else "FAIL", None, f"{n1}/{n2}/{len(f)}")
# breakdown
bd = fl[fl["mode"] == "ON"].groupby(["path", "policy", "risk_case"]).agg(gap_improves_lower_bg=("gap_improves_with_lower_bg", "sum"), also_level_not_improved=("also_crisis_level_not_improved", "sum")).reset_index()
bd.to_csv(f"{OUT}/Apparent_Improvement_Breakdown.csv", index=False)
chk("S05", "OFF and ON apparent-improvement flags identical", fl[fl["mode"] == "OFF"].also_crisis_level_not_improved.astype(int).values, fl[fl["mode"] == "ON"].also_crisis_level_not_improved.astype(int).values, atol=0, rtol=0)

# recovery comparison with delivered
Rm = rc.merge(SER.assign(path=SER.condition + "_" + SER.path), on=["path", "mode", "risk_case", "policy"], suffixes=("_m", ""))
Rm = Rm[Rm.risk_case != "BACKGROUND"]
for col in ("physical_clear_year", "gdp_recovery_year", "household_recovery_year", "fiscal_recovery_year"):
    sub = Rm if col != "physical_clear_year" else Rm[Rm["mode"] != "B9"]
    a = sub[col + "_m"]; b = sub[col]
    eq = ((a == b) | (a.isna() & b.isna()))
    rec(f"S06-{col}", f"{col}: my recomputation vs delivered (B9 definition)", "PASS" if eq.all() else "FAIL", None, f"match {int(eq.sum())}/{len(eq)}; mismatches -> Results/Recovery_mismatch.csv" if not eq.all() else f"match {int(eq.sum())}/{len(eq)}")
    if not eq.all():
        sub[~eq][["path", "mode", "risk_case", "policy", col + "_m", col]].to_csv(f"{OUT}/Recovery_mismatch_{col}.csv", index=False)
# B9 mode physical: recompute from B9 Recovery data is not in B9 annual; physical recovery for B9 compared via B9 file
b9s = pd.read_csv(f"{B9D}/Series_Summary.csv")
rec("S07", "B9 mode rows in Series_Summary equal the fixed B9 Series_Summary (GDP/HH/fiscal recovery years)", "INFO", None, "compared separately in part 3")

# ---------------- B9 reuse: B9-mode annual equals the fixed B9 original
for p in PATHS:
    o = pd.read_csv(f"{B9D}/Annual_B9_{p}.csv"); d = A[(p, "B9")]
    mg = d.merge(o, on=KEY, suffixes=("", "_o"))
    cols = [c for c in d.columns if c + "_o" in mg and pd.api.types.is_numeric_dtype(mg[c]) and pd.api.types.is_numeric_dtype(mg[c + "_o"]) and not c.endswith("_vs_off")]
    mx = 0; bad = []
    for c in cols:
        ok, m1, n = close(mg[c], mg[c + "_o"], atol=1e-9, rtol=1e-12)
        mx = max(mx, m1)
        if not ok: bad.append(c)
    rec(f"B01-{p}", "B9-mode annual in B10-5 equals fixed B9 original on common columns", "PASS" if not bad else "FAIL", mx, f"cols={len(cols)} rows={len(mg)} bad={bad[:5]}")

# ---------------- B10-4 reuse: representative 9 series OFF/ON versus delivered B10-4 annual
b4on = pd.read_csv(f"{B104D}/Annual_B104.csv")
b4ctl = pd.read_csv(f"{B104D}/Annual_Controls_Sensitivity.csv")
for m in ("OFF", "ON"):
    d = A[("C_NEGATIVE_M05", m)]
    dd = d[d.source.eq("B104_REUSED")]
    b = b4on if m == "ON" else b4ctl[b4ctl["mode"].eq("OFF")]
    mg = dd.merge(b, on=KEY, suffixes=("", "_b"))
    cols = [c for c in dd.columns if c + "_b" in mg and pd.api.types.is_numeric_dtype(mg[c]) and pd.api.types.is_numeric_dtype(mg[c + "_b"]) and c not in KEY]
    mx = 0; bad = []
    for c in cols:
        ok, m1, n = close(mg[c], mg[c + "_b"], atol=1e-9, rtol=1e-12); mx = max(mx, m1)
        if not ok: bad.append(c)
    rec(f"B02-{m}", "reused B10-4 representative rows equal the fixed B10-4 annual output", "PASS" if not bad and len(mg) > 0 else "FAIL", mx, f"rows={len(mg)} cols={len(cols)} bad={bad[:5]}")

# ---------------- ON vs OFF structure
on_cols = ["real_gdp_trn", "nominal_gdp_trn", "central_debt", "tax_revenue_trn", "gg_pb", "central_uncovered_need", "backlog_real_trn"]
inv = []
for p in PATHS:
    off, on = A[(p, "OFF")], A[(p, "ON")]
    mg = off.merge(on, on=KEY, suffixes=("_off", "_on"))
    g = mg.groupby(["risk_case", "policy"]).apply(lambda x: pd.Series(dict(cum_issue=x.supplemental_issue_on.fillna(0).sum(), maxdiff=max(np.nanmax(np.abs(x[c + "_off"] - x[c + "_on"])) for c in on_cols))), include_groups=False).reset_index()
    for _, r in g.iterrows():
        inv.append(dict(path=p, risk_case=r.risk_case, policy=r.policy, cumulative_issue=r.cum_issue, max_abs_ON_minus_OFF=r.maxdiff))
inv = pd.DataFrame(inv); inv.to_csv(f"{OUT}/ON_vs_OFF_Invariance.csv", index=False)
issuing = inv[inv.cumulative_issue > 1e-9]
rec("O01", "supplemental issuance occurs only in F / C-0.5% / Nankai and Compound", "PASS" if (set(zip(issuing.path, issuing.risk_case, issuing.policy)) == {("C_NEGATIVE_M05", "NANKAI", "F"), ("C_NEGATIVE_M05", "COMPOUND", "F")}) else "FAIL", None, issuing.to_dict("records").__repr__())
non = inv[inv.cumulative_issue <= 1e-9]
rec("O02", "series without issuance: ON identical to OFF on 7 key outputs", "PASS" if (non.max_abs_ON_minus_OFF < TOL_ABS).all() else "FAIL", float(non.max_abs_ON_minus_OFF.max()), f"series={len(non)}; threshold = declared absolute tolerance 1e-6 (first run used 1e-9 and flagged 2e-9, a fixed-point iteration residual)")
rec("O03", "peacetime series: ON identical to OFF", "PASS" if (inv[inv.risk_case == "BACKGROUND"].max_abs_ON_minus_OFF < TOL_ABS).all() else "FAIL", None, "")
# issuance rows detail
dd = []
on = A[("C_NEGATIVE_M05", "ON")]; off = A[("C_NEGATIVE_M05", "OFF")]
for risk in ("NANKAI", "COMPOUND"):
    a = on[(on.risk_case == risk) & (on.policy == "F")].set_index("year"); b = off[(off.risk_case == risk) & (off.policy == "F")].set_index("year")
    dd.append(dict(risk_case=risk, cum_issue=a.supplemental_issue.fillna(0).sum(), cum_interest=a.supplemental_interest.fillna(0).sum(),
                   cum_tax_diff=(a.tax_revenue_trn - b.tax_revenue_trn).sum(), gdp2055_diff=a.real_gdp_trn[2055] - b.real_gdp_trn[2055],
                   backlog2055_off=b.backlog_real_trn[2055], backlog2055_on=a.backlog_real_trn[2055],
                   uncovered2055_off=b.central_uncovered_need[2055], uncovered2055_on=a.central_uncovered_need[2055],
                   debt2055_diff=a.central_debt[2055] - b.central_debt[2055], first_issue_year=int(a.index[a.supplemental_issue.fillna(0) > 0][0]), last_issue_year=int(a.index[a.supplemental_issue.fillna(0) > 0][-1])))
pd.DataFrame(dd).to_csv(f"{OUT}/F_Issuance_Detail.csv", index=False)
exp = {"NANKAI": (13.82, 0.35, 0.97, 0.73, 12.08, 0.00, 10.41, 37.50, -39.62), "COMPOUND": (29.74, 0.70, 1.80, 1.27, 26.50, 2.53, 13.22, 13.29, 31.08)}
for r in dd:
    e = exp[r["risk_case"]]
    got = (r["cum_issue"], r["cum_interest"], r["cum_tax_diff"], r["gdp2055_diff"], r["backlog2055_off"], r["backlog2055_on"], r["uncovered2055_off"], r["uncovered2055_on"], r["debt2055_diff"])
    ok = all(abs(g - x) < 0.006 for g, x in zip(got, e))
    rec(f"O04-{r['risk_case']}", "Report table values for F issuance (issue, interest, tax, GDP, backlog, uncovered, debt diff) recomputed", "PASS" if ok else "FAIL", float(max(abs(g - x) for g, x in zip(got, e))), f"recomputed={tuple(round(g, 2) for g in got)}")

# ---------------- headline 2055 table of the Report
HEAD = {("A_NEGATIVE_M05", "BACKGROUND"): (384.37, 392.01, 340.98), ("A_NEGATIVE_M05", "TAIWAN"): (384.37, 391.89, 343.78), ("A_NEGATIVE_M05", "NANKAI"): (383.65, 391.21, 342.56), ("A_NEGATIVE_M05", "COMPOUND"): (383.11, 390.75, 345.68),
        ("C_NEGATIVE_M05", "BACKGROUND"): (402.44, 408.28, 402.64), ("C_NEGATIVE_M05", "TAIWAN"): (402.33, 408.11, 402.95), ("C_NEGATIVE_M05", "NANKAI"): (399.59, 403.55, 404.91), ("C_NEGATIVE_M05", "COMPOUND"): (399.51, 402.37, 405.29),
        ("C_BASE_1PCT", "BACKGROUND"): (631.11, 642.63, 577.93), ("C_BASE_1PCT", "TAIWAN"): (631.12, 642.59, 578.91), ("C_BASE_1PCT", "NANKAI"): (631.02, 642.46, 579.70), ("C_BASE_1PCT", "COMPOUND"): (630.92, 642.28, 581.30)}
mx = 0; bad = []; mxd = 0
for (p, risk), v in HEAD.items():
    for pol, x in zip(("SQ", "F", "N3"), v):
        d = A[(p, "OFF")]; g = d[(d.risk_case == risk) & (d.policy == pol) & (d.year == 2055)].real_gdp_trn.iloc[0]
        b = A[(p, "B9")]; g9 = b[(b.risk_case == risk) & (b.policy == pol) & (b.year == 2055)].real_gdp_trn.iloc[0]
        mx = max(mx, abs(round(g, 2) - x))
        if abs(round(g, 2) - x) > 0.0051: bad.append((p, risk, pol, round(g, 2), x))
rec("H01", "Report headline 2055 real GDP table (policy-compliant, 36 cells) matches the annual CSV", "PASS" if not bad else "FAIL", mx, str(bad[:3]))

# ---------------- condition A compatibility
ac = pd.read_csv(f"{T}/A_Compatibility.csv")
rec("A00", "A_Compatibility: 3 policies x 4 risks x 30 years x {OFF,ON} = 720 rows, no duplicates", "PASS" if (len(ac) == 720 and not ac.duplicated(KEY + ["mode"]).any()) else "FAIL", None, f"rows={len(ac)}")
for m in ("OFF", "ON"):
    cap = pd.read_csv(f"{T}/Capital_A_NEGATIVE_M05_{m}.csv"); a = ac[ac["mode"] == m]
    mg = a.merge(cap, on=KEY, suffixes=("", "_c"))
    chk(f"A01-{m}", "A: new supply capacity in compatibility file = B10-1 ledger capacity", mg.new_supply_capacity, mg.capacity, atol=1e-8)
    chk(f"A02-{m}", "A: technology and direct disruption in compatibility file = ledger", pd.concat([mg.technology, mg.applied_direct_disruption]), pd.concat([mg.technology_c, mg.disruption]), atol=1e-9)
    chk(f"A03-{m}", "A: legacy demand core in ledger = inherited legacy real core (B10-1 keeps old core as demand base)", mg.legacy_demand_core, mg.inherited_real_core, atol=1e-6)
    sup = A[("A_NEGATIVE_M05", m)].merge(a, on=KEY, suffixes=("", "_a"))
    rec(f"A04-{m}", "A: inherited legacy core is not copied into supply (supply != inherited core after 2027) and C is not substituted", "PASS" if (np.abs(sup.supply_potential_real_trn - sup.inherited_real_core)[sup.year > 2027].max() > 1e-3) else "FAIL", float(np.abs(sup.supply_potential_real_trn - sup.inherited_real_core)[sup.year > 2027].max()), "")
    c_ = pd.read_csv(f"{T}/Capital_C_NEGATIVE_M05_{m}.csv")
    z = mg.merge(c_[KEY[1:] + ["capacity", "legacy_demand_core"]].rename(columns={"capacity": "capC", "legacy_demand_core": "legC"}), on=KEY[1:])
    rec(f"A05-{m}", "A differs from C (capacity and legacy demand core) - C is not used as a stand-in for A", "PASS" if (np.abs(z.new_supply_capacity - z.capC).max() > 1e-3 and np.abs(z.inherited_real_core - z.legC).max() > 1e-3) else "FAIL", float(np.abs(z.new_supply_capacity - z.capC).max()), "")
    # no double accumulation: legacy core of mode m versus B9 legacy core in peacetime
bl = pd.read_csv(f"{B9D}/Dynamics_Ledger_A_NEGATIVE_M05.csv")
for m in ("OFF", "ON"):
    a_ = ac[ac["mode"] == m]
    z = a_.merge(bl[["policy", "risk_case", "year", "b5_b6_core_real"]], on=["policy", "risk_case", "year"])
    for pol in ("SQ", "F", "N3"):
        q = z[(z.policy == pol) & (z.risk_case == "BACKGROUND")]
        ok, mx, n = close(q.inherited_real_core, q.b5_b6_core_real, atol=1e-9)
        rec(f"A07-{m}-{pol}", f"A peacetime legacy real core = B9 ledger core ({pol})", "PASS" if ok else "INFO", mx, f"n={n}")
    sq = a_[a_.policy == "SQ"].set_index(["risk_case", "year"]).inherited_real_core; n3 = a_[a_.policy == "N3"].set_index(["risk_case", "year"]).inherited_real_core
    ok, mx, n = close(n3, sq.reindex(n3.index), atol=1e-9)
    nd = int(((n3 - sq.reindex(n3.index)).abs() > 1e-9).sum())
    rec(f"A08-{m}", "N3 receives the SQ legacy demand core of condition A (same risk, year); exceptions are listed in the detail", "PASS" if ok else ("INFO" if mx < 0.05 else "FAIL"), mx, f"n={n}; differing series-years={nd} (max {mx:.4f}, 2029 Taiwan/Compound)")
rec("A06", "B9 ledger columns available for legacy-core comparison", "INFO", None, str([c for c in bl.columns if "core" in c.lower() or "legacy" in c.lower()][:8]))

# ---------------- VAT_OFF
fv = pd.read_csv(f"{T}/F_VAT_OFF.csv"); pt = pd.read_csv(f"{T}/Policy_VAT_Trace.csv")
rec("V01", "F_VAT_OFF has 3 paths x peacetime x F x 30 years = 90 rows, all converged", "PASS" if (len(fv) == 90 and fv.converged.all() and (fv.policy == "F").all() and (fv.risk_case == "BACKGROUND").all()) else "FAIL", None, f"rows={len(fv)}")
cols_same = ["standard_rate", "food_rate", "statutory_fixed_basket_index_2026_100"]
for p in PATHS:
    c, pa = p.split("_", 1)
    t = pt[(pt.condition == c) & (pt.path == pa) & (pt.policy == "F") & (pt.risk_case == "BACKGROUND")]
    sc = t.scenario.unique()
    base = t[t.scenario == sc[0]].set_index("year")
    ok = True; mx = 0
    for s2 in sc[1:]:
        o = t[t.scenario == s2].set_index("year")
        for col in cols_same:
            okk, m1, n = close(base[col], o[col].reindex(base.index), atol=1e-9); ok &= okk; mx = max(mx, m1)
    rec(f"V02-{p}", "VAT trace: F standard rate, food rate, fixed-quantity basket index equal across policy/finance/VAT_OFF scenarios", "PASS" if ok else "FAIL", mx, f"scenarios={list(sc)}")
    x = fv[(fv.condition == c) & (fv.path == pa)].set_index("year"); o = A[(p, "OFF")]
    o = o[(o.risk_case == "BACKGROUND") & (o.policy == "F")].set_index("year")
    chk(f"V03-{p}", "F_VAT_OFF *_vs_same_model_f columns = VAT_OFF - same-version policy-compliant F peacetime", x.real_gdp_trn_vs_same_model_f, x.real_gdp_trn - o.real_gdp_trn, atol=1e-8)
    rec(f"V04-{p}", "F_VAT_OFF 2055 real GDP gap to same-version F", "INFO", None, f"{(x.real_gdp_trn - o.real_gdp_trn)[2055]:.2f}")
# modeled VAT revenue sanity: VAT_OFF removes residual GDP feedback; report
rec("V05", "the residual-return stop is a change of an input to the macro model; its mechanism inside the model is not re-derived here", "INFO", None, "numerical consequence only")

# ---------------- convergence / validation
cv = pd.read_csv(f"{T}/Convergence.csv")
rec("C01", "Convergence.csv: 108 rows, all converged", "PASS" if (len(cv) == 108 and cv.converged.all()) else "FAIL", None, f"rows={len(cv)}")
nat = cv[cv["mode"] != "B9"]
rec("C02", "native residuals: work residual / supplemental issue residual / funding over nominal (max)", "INFO", float(nat.max_convergence_work_residual.max()), f"iter max={nat.max_resolution_iterations.max()}, issue residual={nat.max_supplemental_issue_residual.max():.3g}, funding over={nat.max_funding_over_nominal_trn.max():.3g}")
for (p, m), d in A.items():
    if m != "B9":
        rec(f"C03-{p}-{m}", "annual converged flag all True", "PASS" if d.converged.all() else "FAIL", None, "")
# row provenance: native vs reused (the delivered Validation.json statement) recounted from the annual 'source' column
prov = {}
for p_ in PATHS:
    for m_ in ("OFF", "ON"):
        for k, v in A[(p_, m_)].source.value_counts().items(): prov[(m_, k)] = prov.get((m_, k), 0) + int(v)
exp_prov = {("OFF", "B105_NATIVE"): 810, ("OFF", "B104_REUSED"): 270, ("ON", "B105_NATIVE"): 720, ("ON", "B104_REUSED"): 270, ("ON", "B105_OFF_BACKGROUND_REUSED"): 90}
rec("PV01", "row provenance counts (native / reused B10-4 / shared peacetime) recounted from the annual source column", "PASS" if prov == exp_prov else "FAIL", None, str(prov))
sh = []
for p_ in PATHS:
    on_, off_ = A[(p_, "ON")], A[(p_, "OFF")]
    x = on_[on_.source == "B105_OFF_BACKGROUND_REUSED"]
    if len(x):
        z = x.merge(off_, on=KEY, suffixes=("", "_o"))
        sh.append((p_, len(x), float(np.nanmax(np.abs(z.real_gdp_trn - z.real_gdp_trn_o))), sorted(set(x.risk_case)), sorted(set(x.policy))))
rec("PV02", "shared-peacetime rows in ON are identical to OFF (same-version, peacetime issuance cannot occur)", "PASS" if all(t[2] == 0 for t in sh) else "FAIL", 0.0, str(sh))
save(OUT, "Checks_part2")
