"""Part 3: independent re-aggregation of the delivered Series_Summary from annual CSVs (own-peacetime, common-SQ-peacetime,
B9/B10/uniform references, signed vs losses-only, apparent-improvement counts, B9-definition recovery years), 2055 table.
Usage: Check_B11_part3.py T OUT"""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from Common import *
T, OUT = sys.argv[1], sys.argv[2]
YEARS = list(range(2026, 2056)); START = {"TAIWAN": 2028, "NANKAI": 2032, "COMPOUND": 2032}
S = pd.read_csv(f"{T}/Series_Summary.csv"); S["route"] = S.condition + "_" + S.path
cache = {}
def an(mode, route, risk):
    k = (mode, route, risk)
    if k not in cache:
        f = f"{T}/Annual/{route}__{mode}__{risk}.csv"
        cache[k] = pd.read_csv(f) if os.path.exists(f) else None
    return cache[k]
def ser(d, col, pol):
    x = d[d.policy == pol].set_index("year")[col]; return x.reindex(YEARS)
def streak(ok, st, n=3):
    ys = [y for y in YEARS if y >= st]
    for i in range(len(ys) - n + 1):
        if all(bool(ok.get(y, False)) for y in ys[i:i + n]): return ys[i]
    return np.nan
out = []; flags = []
for _, s in S.iterrows():
    mode, route, risk, pol = s["mode"], s.route, s.risk_case, s.policy
    c = an(mode, route, risk); b = an(mode, route, "BACKGROUND")
    if c is None or b is None: continue
    R = ser(c, "real_gdp_trn", pol); BG = ser(b, "real_gdp_trn", pol); SQ = ser(b, "real_gdp_trn", "SQ")
    row = dict(mode=mode, route=route, risk_case=risk, policy=pol)
    if risk != "BACKGROUND":
        gap = R - BG
        row.update(signed_own_bg=gap.sum(), loss_only=-gap.clip(upper=0).sum(), signed_sq_bg=(R - SQ).sum(), signed_bg_level_vs_sq=(BG - SQ).sum(), own_above=int((gap > 1e-12).sum()))
        for ref, tag in (("B9", "b9"), ("B10", "b10"), ("B113_uniform", "uniform")):
            if ref == mode: continue
            c2 = an(ref, route, risk); b2 = an(ref, route, "BACKGROUND")
            if c2 is None or b2 is None: continue
            R2 = ser(c2, "real_gdp_trn", pol); B2 = ser(b2, "real_gdp_trn", pol); gap2 = R2 - B2
            dgap = gap - gap2; dbg = BG - B2; dcr = R - R2
            f1 = (dgap > 0) & (dbg < 0); f2 = f1 & (dcr <= 0)
            if tag == "b9": row.update(signed_level_vs_b9=(R - R2).sum(), signed_bg_level_vs_b9=(BG - B2).sum(), signed_crisis_gap_change_vs_b9=dgap.sum())
            row["apparent_" + tag] = int(f2.sum()); row["gapimp_" + tag] = int(f1.sum())
            for y in YEARS: flags.append(dict(mode=mode, route=route, risk_case=risk, policy=pol, ref=tag, year=y, gap_improves=bool(f1[y]), apparent=bool(f2[y])))
        # recovery (B9 definition)
        HH = ser(c, "household_real_resources", pol); HB = ser(b, "household_real_resources", pol)
        UC = ser(c, "central_uncovered_need", pol); UB = ser(b, "central_uncovered_need", pol)
        PB = ser(c, "gg_pb", pol); PBB = ser(b, "gg_pb", pol); NB = ser(b, "nominal_gdp_trn", pol)
        st = START[risk]
        row["gdp_recovery_year"] = streak(R >= 0.99 * BG, st); row["household_recovery_year"] = streak(HH >= 0.99 * HB, st)
        row["fiscal_recovery_year"] = streak((UC <= UB + 0.01) & ((PB - PBB) >= -0.01 * NB), st)
        if "backlog_real_trn" in c:
            bl = ser(c, "backlog_real_trn", pol); pc = [y for y in YEARS if y >= st and bl[y] < 1e-9]
            row["physical_clear_year"] = pc[0] if pc else np.nan
    row["real_gdp_trn_2055"] = R[2055]
    out.append(row)
M = pd.DataFrame(out); M.to_csv(f"{OUT}/Recomputed_Series_Summary_B11.csv", index=False)
pd.DataFrame(flags).to_csv(f"{OUT}/Apparent_Flags_B11.csv", index=False)
keys = ["mode", "risk_case", "policy"]; S2 = S.assign(route=S.condition + "_" + S.path)
J = S2.merge(M, on=["mode", "route", "risk_case", "policy"], suffixes=("", "_m"))
rec("S00", "series matched between delivered Series_Summary and recompute", "INFO", None, f"delivered rows={len(S)} matched={len(J)} (modes {sorted(J['mode'].unique())})")
for col in ["signed_own_bg", "loss_only", "signed_sq_bg", "signed_bg_level_vs_sq", "signed_level_vs_b9", "signed_bg_level_vs_b9", "signed_crisis_gap_change_vs_b9", "real_gdp_trn_2055"]:
    if col + "_m" in J:
        ok, mx, n = close(J[col], J[col + "_m"]); rec(f"S01-{col}", f"{col}: delivered = independent recompute", "PASS" if ok else "FAIL", mx, f"n={n}")
for col in ["own_above"]:
    d = J[(J.risk_case != "BACKGROUND") & J[col].notna()]; ok = (d[col] == d[col + "_m"]).all(); rec(f"S02-{col}", "count of years crisis GDP above own peacetime (crisis series)", "PASS" if ok else "FAIL", None, f"n={len(d)}")
    z = J[J.risk_case == "BACKGROUND"]; rec("S02b", "peacetime rows: own_above delivered as 0 (by definition)", "PASS" if (z[col].fillna(0) == 0).all() else "FAIL", None, f"n={len(z)}")
for col in ["apparent_b9", "apparent_b10", "apparent_uniform"]:
    if col + "_m" in J:
        d = J[J[col].notna() & J[col + "_m"].notna()]
        ok = (d[col] == d[col + "_m"]).all(); rec(f"S03-{col}", f"{col}: apparent-improvement year count recomputed", "PASS" if ok else "FAIL", float((d[col] - d[col + "_m"]).abs().max()) if len(d) else None, f"n={len(d)} total={int(d[col].sum())}")
for col in ["physical_clear_year", "gdp_recovery_year", "household_recovery_year", "fiscal_recovery_year"]:
    if col + "_m" in J:
        d = J.copy(); a = d[col]; b = d[col + "_m"]; same = (a == b) | (a.isna() & b.isna())
        rec(f"S04-{col}", f"{col}: delivered = recomputed (B9 definition; blank = not reached/not applicable)", "PASS" if same.all() else "FAIL", None, f"match {int(same.sum())}/{len(d)} {J.loc[~same, ['mode','route','risk_case','policy']].head(3).values.tolist()}")
# apparent totals by method
for mode in ("B113_uniform", "B113_reallocation"):
    d = J[(J["mode"] == mode)]
    for col in ("apparent_b9", "apparent_b10"):
        rec(f"S05-{mode}-{col}", f"{mode}: total apparent-improvement years vs {col[9:]} (27 crisis series x 29-30 years)", "INFO", None, f"sum={int(d[col].sum())} gapimp={int(M[(M['mode']==mode)]['gapimp_'+col[9:]].sum())}")
# Report tables: peacetime summary 2055 diff, N3 above own peacetime, loss-only
sm = S[S["mode"].isin(["B113_uniform", "B113_reallocation"])]
u = sm[sm["mode"] == "B113_uniform"]; r_ = sm[sm["mode"] == "B113_reallocation"]
for (what, col) in (("N3 crisis years above own peacetime (9 crisis series)", "own_above"), ("N3 loss-only cumulative (9 crisis series)", "loss_only")):
    x = [float(d[(d.policy == "N3") & (d.risk_case != "BACKGROUND")][col].sum()) for d in (u, r_)]
    rec(f"T01-{col}", what + " uniform -> reallocation", "INFO", None, f"{x[0]:.2f} -> {x[1]:.2f}")
save(OUT, "Checks_B11_part3")
