"""Part 6: inherited fixed inputs and condition-A rules. Usage: Check_B11_part6.py T B105_DIR WORKDIR OUT
T = delivered B11-4 folder; B105_DIR = fixed B10-5 folder; WORKDIR = my re-execution (native/...)."""
import sys, os, json, glob, re, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from Common import *
T, B5, W, OUT = sys.argv[1:5]
acc = {}
POL = ("SQ", "F", "N3")
def A_(i, name, a, b, atol=TOL_ABS, rtol=TOL_REL):
    ok, mx, n = close(a, b, atol, rtol); s = acc.setdefault(i, dict(name=name, ok=True, mx=0.0, n=0)); s["ok"] &= ok; s["mx"] = max(s["mx"], mx); s["n"] += n
INFO = {}
b5cap = {p: pd.read_csv(f"{B5}/Capital_{p}_OFF.csv") for p in PATHS}
b5rec = {p: pd.read_csv(f"{B5}/Recovery_{p}_OFF.csv") for p in PATHS}
b5ann = {p: pd.read_csv(f"{B5}/Annual_{p}_OFF.csv") for p in PATHS}
keys = ["risk_case", "policy", "year"]
dam = []; labrows = []
for mode in MODE2:
    for p in PATHS:
        for r in RISKS:
            I = pd.read_csv(f"{T}/Investment/{mode}__{p}__{r}.csv")
            c = b5cap[p][b5cap[p].risk_case == r]
            j = I.merge(c, on=["policy", "year"], suffixes=("", "_b10"))
            A_("I01", "technology index equals B10-5 (unchanged growth/technology input)", j.technology, j.technology_b10, 1e-9, 1e-9)
            A_("I02", "direct disruption factor equals B10-5", j.disruption, j.disruption_b10, 1e-9, 1e-9)
            if "labor_index" in c:
                rel = ((j.labor_index - j.labor_index_b10) / j.labor_index_b10)
                for pol in POL: labrows.append(dict(mode=mode, route=p, risk=r, policy=pol, max_rel_diff=float(rel[j.policy == pol].abs().max()), mean_rel_diff=float(rel[j.policy == pol].mean())))
            rc = b5rec[p][b5rec[p].risk_case == r]
            try: R = pd.read_csv(f"{T}/Recovery/{mode}__{p}__{r}.csv")
            except FileNotFoundError: R = None
            if R is not None:
                jr = R.merge(rc, on=["policy", "year"], suffixes=("", "_b10"))
                A_("I04", "Taiwan damage (real) equals B10-5 (fixed disaster rate, old-exposure basis)", jr.damage_tw_real_trn, jr.damage_tw_real_trn_b10, 1e-9, 1e-9)
                A_("I05", "workforce limit equals B10-5", jr.workforce_limit_b8, jr.workforce_limit_b8_b10, 1e-9, 1e-9) if "workforce_limit_b8_b10" in jr else None
                dam.append(dict(mode=mode, route=p, risk=r, policy="all", max_abs_damage_na_diff=float((jr.damage_na_real_trn - jr.damage_na_real_trn_b10).abs().max()), sum_damage_na=float(jr.damage_na_real_trn.sum()), sum_damage_na_b10=float(jr.damage_na_real_trn_b10.sum()),
                    max_abs_materials_limit_diff=float((jr.materials_limit_b8 - jr.materials_limit_b8_b10).abs().max()) if "materials_limit_b8_b10" in jr else None))
LR = pd.DataFrame(labrows); LR.to_csv(f"{OUT}/Labor_Index_vs_B10_B11.csv", index=False)
rec("I03", "labor index differs from B10-5 (INFO): lower by up to the shown fraction; skill factor is 1.0 in the check series, so it is not the B10-2 skill factor; presumably endogenous (labor follows output/demand) - cause not isolated", "INFO", float(LR.max_rel_diff.max()), f"mean rel diff {LR.mean_rel_diff.mean():.4f}; by method {LR.groupby('mode').mean_rel_diff.mean().round(4).to_dict()}")
for i, s in acc.items(): rec(i, s["name"], "PASS" if s["ok"] else "FAIL", s["mx"], f"n={s['n']}")
D = pd.DataFrame(dam); D.to_csv(f"{OUT}/Damage_Limits_vs_B10_B11.csv", index=False)
na = D[D.risk.isin(["NANKAI", "COMPOUND"])]
rec("I06", "Nankai damage: anchored to the old capital proxy, differs from B10-5 by at most (INFO)", "INFO", float(na.max_abs_damage_na_diff.max()), f"sum diff relative: {float((na.sum_damage_na/na.sum_damage_na_b10).min()):.6f}..{float((na.sum_damage_na/na.sum_damage_na_b10).max()):.6f}")
# A-compat rules
AC = pd.read_csv(f"{T}/A_Compatibility.csv"); rec("A00", "A_Compatibility.csv rows (A route, 3 policies x 4 risks x 30 yrs x 2 methods)", "PASS" if len(AC) == 720 else "FAIL", None, f"rows={len(AC)} cols={list(AC.columns)}")
rec("A01", "A_Compatibility.source values (INFO)", "INFO", None, str(AC.source.value_counts().to_dict()))
na_price = AC.A_inherited_price.isna(); rec("A02", "inherited price missing rows are marked: source of NaN rows (N/A provenance)", "INFO", None, f"NaN inherited-price rows={int(na_price.sum())}; sources among NaN: {AC[na_price].source.value_counts().to_dict()}; by mode {AC[na_price]['mode'].value_counts().to_dict()}")
for mode in MODE2:
    a = AC[AC["mode"] == mode]
    for r in RISKS:
        pass
    ann = {r: pd.read_csv(f"{T}/Annual/A_NEGATIVE_M05__{mode}__{r}.csv") for r in RISKS}
    I = {r: pd.read_csv(f"{T}/Investment/{mode}__A_NEGATIVE_M05__{r}.csv") for r in RISKS}
    for r in RISKS:
        x = a[a.risk_case == r].merge(I[r][["policy", "year", "legacy_demand_core", "capacity"]], on=["policy", "year"], how="left")
        A_("A03", "A: legacy demand core in the ledger = A_Compatibility legacy core", x.legacy_demand_core, x.A_legacy_core, 1e-6, 1e-9)
        rec(f"A04-{mode}-{r}", "A is not a copy of C: legacy core and capacity differ from C", "PASS" if (x.A_legacy_core - x.C_legacy_core).abs().max() > 1e-3 else "FAIL", float((x.A_legacy_core - x.C_legacy_core).abs().max()), "")
        # N3 inherits SQ legacy core under A (same risk, year)
        y = a[a.risk_case == r].pivot_table(index="year", columns="policy", values="A_legacy_core")
        d = (y["N3"] - y["SQ"]).abs()
        rec(f"A05-{mode}-{r}", "FINDING: A route, N3 legacy demand core vs SQ (B10-5: equal within 0.026); B11 N3 core is lower in the years listed", "PASS" if d.max() < 1e-6 else "INFO", float(d.max()), f"years differing > 1e-6: {int((d > 1e-6).sum())}")
        if mode == "B113_uniform" and r == "NANKAI":
            b10c = pd.read_csv(f"{B5}/A_Compatibility.csv"); b10c = b10c[(b10c["mode"] == "OFF")]
            for pol in POL:
                xx = a[(a.risk_case == r) & (a.policy == pol)].merge(b10c[(b10c.risk_case == r) & (b10c.policy == pol)], on="year")
                rec(f"A06-{pol}", f"A legacy core in B11 vs fixed B10-5 ({pol}, Nankai): " + ("identical (restored core unchanged)" if (xx.A_legacy_core - xx.inherited_real_core).abs().max() < 1e-6 else "DIFFERS"), "PASS" if (xx.A_legacy_core - xx.inherited_real_core).abs().max() < 1e-6 else "INFO", float((xx.A_legacy_core - xx.inherited_real_core).abs().max()), "")
for i, s in acc.items():
    if i == "A03": rec(i, s["name"], "PASS" if s["ok"] else "FAIL", s["mx"], f"n={s['n']}")
# native-run based checks: VAT trace vs B10-5, schedules vs delivered Native_Schedules.json, Dependencies
vt = pd.read_csv(f"{B5}/Policy_VAT_Trace.csv"); vt = vt[(vt["mode"] == "OFF") & (vt.scenario == "BASE")]
rate_cols = ["standard_rate", "food_rate", "statutory_fixed_basket_index_2026_100", "maximum_relief_rate", "education_coverage", "medical_coverage", "residential_rent_coverage", "land_asset_coverage", "small_newly_liable_coverage", "education_recovery_coverage", "medical_recovery_coverage", "residential_rent_recovery_coverage", "land_asset_recovery_coverage", "small_newly_liable_recovery_coverage"]
ns = json.load(open(f"{T}/Native_Schedules.json")); dep_bad = []; vat_n = 0; vat_bad = []; sch_bad = []
for nd in sorted(glob.glob(f"{W}/native/*")):
    tag = os.path.basename(nd)
    v = pd.read_csv(f"{nd}/VAT_Trace.csv"); base = v[v.scenario == "BASE"]
    j = base.merge(vt, on=["condition", "path", "risk_case", "policy", "year"], suffixes=("", "_b10"))
    for c in rate_cols:
        ok, mx, n = close(j[c], j[c + "_b10"], 1e-9, 1e-12); vat_n += n
        if not ok: vat_bad.append((tag, c, mx))
    s = json.load(open(f"{nd}/Schedule.json"))
    if json.dumps(s, sort_keys=True) != json.dumps(ns[tag], sort_keys=True): sch_bad.append(tag)
    dkeys = list(json.load(open(f"{nd}/Dependencies.json")))
    if any(re.search(r"b2-?[34]|facility|feedback", k, re.I) for k in dkeys): dep_bad.append(tag)
rec("V01", "F revised VAT policy inputs (standard rate, food rate, fixed basket index, relief rate, coverages) in my re-execution equal the fixed B10-5 trace", "PASS" if not vat_bad else "FAIL", None, f"cells={vat_n} bad={vat_bad[:3]}")
rec("V02", "F VAT rates: standard 10%->5%, food 8%->1%->5% path; statutory basket index path from the trace (INFO)", "INFO", None, f"standard_rate range {vt.standard_rate.min()}..{vt.standard_rate.max()}; food_rate {vt.food_rate.min()}..{vt.food_rate.max()}")
rec("V03", "Native_Schedules.json (delivered) equals the Schedule.json produced by my re-execution (6 jobs)", "PASS" if not sch_bad else "FAIL", None, f"mismatched={sch_bad}")
rec("V04", "B2-3 (facility) / B2-4 (feedback) are not among the dependencies of my re-executed runs", "PASS" if not dep_bad else "FAIL", None, f"jobs with hits={dep_bad}")
rec("V05", "50:50 split of F transition/VAT proceeds, N3 B1-fixed tax rate: only verifiable through the fixed native validations (not independently re-derived here)", "INFO", None, "the 50:50 rule and the B1 N3 tax are fixed inputs read by the pinned runner; I compared outputs only through re-execution parity and through the delivered native validation (Checks.csv F_statutory_VAT rows)")
save(OUT, "Checks_B11_part6")
