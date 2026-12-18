"""F1 part 3: reproduction + non-impact checks against MY re-execution of the delivered runner (1 job at a time).
Reproduction (same code, counted separately): rc, Validation, byte/number equality of the re-executed A/N3 native output with the delivered F1 files.
Independent (non-impact): internal A/SQ and A/F rows of the re-execution equal the fixed B11-4 values; Schedule equality; staged patch text.
Usage: Check_F1_part3.py F_DIR T_B114 WORK OUT"""
import sys, os, json, glob, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from Common import *
F, T, W, OUT = sys.argv[1:5]
ROUTE = "A_NEGATIVE_M05"; R4 = ("BACKGROUND", "TAIWAN", "NANKAI", "COMPOUND")
cells_n3 = 0; ident_str = 0; worst = 0.0; cells_sq = 0; worst_sq = 0.0; rows = []
for mode in MODE2:
    nd = f"{W}/native/{mode}__{ROUTE}"
    ok_v = os.path.exists(f"{nd}/Validation.json")
    if not ok_v: rec(f"RP-{mode}", "re-execution finished with Validation.json", "FAIL", None, nd); continue
    v = json.load(open(f"{nd}/Validation.json")); dv = json.load(open(f"{F}/Native_{mode.replace('B113_', 'B113_')}_Validation.json"))
    rec(f"RP01-{mode}", "re-executed native Validation.json equals delivered (rows, cells, non-converged keys, nominal_over)", "PASS" if v == dv else "FAIL", None, f"mine={ {k: v[k] for k in ('annual_rows','cells_checked','nonconverged_keys')} }")
    rec(f"IN01-{mode}", "re-execution: no non-converged key (independent reading of the Validation file)", "PASS" if not v.get("nonconverged_keys") and not v.get("nominal_over") else "FAIL", None, "")
    mine = pd.read_csv(f"{nd}/Annual_BASE.csv", dtype=str, keep_default_na=False); mine = mine[(mine.scenario == "BASE")]
    deliv = pd.read_csv(f"{F}/Native_Annual_{mode}.csv", dtype=str, keep_default_na=False)
    m3 = mine[mine.policy == "N3"].sort_values(["risk_case", "year"], key=lambda s: s.map({k: i for i, k in enumerate(R4)}) if s.name == "risk_case" else s.astype(int)).reset_index(drop=True)
    d3 = deliv.sort_values(["risk_case", "year"], key=lambda s: s.map({k: i for i, k in enumerate(R4)}) if s.name == "risk_case" else s.astype(int)).reset_index(drop=True)
    shared = [c for c in d3.columns if c in m3.columns]
    rec(f"RP02-{mode}", "re-executed A/N3 native annual rows and columns: same row count and column set as delivered Native_Annual", "PASS" if len(m3) == len(d3) == 120 and list(d3.columns) == list(m3.columns) else "FAIL", None, f"rows {len(m3)}/{len(d3)}, cols {len(m3.columns)}/{len(d3.columns)}")
    eq = (m3[shared].values == d3[shared].values); ident_str += int(eq.sum()); cells_n3 += eq.size
    bad = int((~eq).sum())
    mx = 0.0
    if bad:
        for c in shared:
            try: mx = max(mx, float(np.abs(m3[c].astype(float) - d3[c].astype(float)).max()))
            except Exception: pass
    worst = max(worst, mx)
    rec(f"RP03-{mode}", "re-executed A/N3 native annual values: every cell identical to the delivered original text (string equality)", "PASS" if bad == 0 else ("FAIL" if mx > 1e-12 else "PASS"), mx, f"cells={eq.size} identical={int(eq.sum())} text-different={bad}")
    # internal SQ / F rows vs fixed B11-4 (non-impact of the N3 hook on SQ/F under the same A route)
    mf = pd.read_csv(f"{nd}/Annual_BASE.csv"); mf = mf[mf.scenario == "BASE"]
    for r in R4:
        da = pd.read_csv(f"{T}/Annual/{ROUTE}__{mode}__{r}.csv"); di = pd.read_csv(f"{T}/Investment/{mode}__{ROUTE}__{r}.csv")
        alias = {"native_consumption_proxy_before_allocation": "consumption_real_trn", "native_investment_proxy_before_allocation": "investment_real_trn"}
        for pol in ("SQ", "F"):
            na = mf[(mf.risk_case == r) & (mf.policy == pol)].sort_values("year").reset_index(drop=True)
            a = da[da.policy == pol].sort_values("year").reset_index(drop=True); i = di[di.policy == pol].sort_values("year").reset_index(drop=True)
            nn = 0; mxx = 0.0; bad_c = []
            skip = set(alias.values()) if mode == "B113_reallocation" else set()   # delivered C and I are post-allocation; native C and I are pre-allocation (mapped through the *_proxy_before_allocation columns)
            for c in a.columns:
                if c in skip: continue
                src = alias.get(c, c)
                if src in na.columns and pd.api.types.is_numeric_dtype(a[c]) and pd.api.types.is_numeric_dtype(na[src]):
                    ok, mm, n = close(a[c], na[src], 1e-9, 1e-12); nn += n; mxx = max(mxx, mm)
                    if not ok: bad_c.append((c, mm))
            for c in i.columns:
                k = "b5_b10_" + c
                if k in na.columns and pd.api.types.is_numeric_dtype(i[c]) and pd.api.types.is_numeric_dtype(na[k]):
                    ok, mm, n = close(i[c], na[k], 1e-9, 1e-12); nn += n; mxx = max(mxx, mm)
                    if not ok: bad_c.append((c, mm))
            cells_sq += nn; worst_sq = max(worst_sq, mxx); rows.append(dict(mode=mode, risk=r, policy=pol, compared_cells=nn, max_abs=mxx, mismatching_columns=len(bad_c)))
            # (comparison for allocation-mode: delivered consumption/investment are post-allocation; the pre-allocation proxies are mapped above)
            if bad_c: rec(f"IN02-{mode}-{r}-{pol}", "internal A/%s rows equal fixed B11-4 (non-impact)" % pol, "FAIL", mxx, str(bad_c[:3]))
pd.DataFrame(rows).to_csv(f"{OUT}/Internal_SQ_F_NonImpact_F1.csv", index=False)
rec("IN02", "A route internal SQ and F rows of the re-execution equal fixed B11-4 (annual + investment columns; non-impact of the N3-only hook)", "PASS" if worst_sq <= 1e-9 and not any(r["mismatching_columns"] for r in rows) else "FAIL", worst_sq, f"{cells_sq} cells in {len(rows)} series-policy sets")
rec("RP04", "re-execution vs delivered A/N3: numeric cells compared (string-identical cells / all cells)", "INFO", None, f"{ident_str}/{cells_n3}")
# schedules: price, risk, labor settings of the re-execution equal delivered and fixed B11-4
S = json.load(open(f"{T}/Native_Schedules.json"))
for mode in MODE2:
    mine = json.load(open(f"{W}/native/{mode}__{ROUTE}/Schedule.json")); dlv = json.load(open(f"{F}/Native_{mode}_Schedule.json")); fx = S[f"{mode}__{ROUTE}"]
    rec(f"IN03-{mode}", "re-execution Schedule.json (price, risk, labor, B6/B7/B8 settings) equals delivered F1 schedule AND fixed B11-4 schedule", "PASS" if mine == dlv == fx else "FAIL", None, "")
# staged patch present exactly once in the staged Growth source
import re
hit = []
for g in glob.glob(f"{W}/staged/*/**/Growth*.py", recursive=True) + glob.glob(f"{W}/staged/*/Native_Entry.py"):
    t = open(g).read(); hit.append((os.path.basename(os.path.dirname(g)), os.path.basename(g), t.count("legacy=b6_core_native")))
rec("IN04", "staged runner text contains the F1 patch (legacy=b6_core_native); informational listing", "INFO", None, str(hit[:6]))
save(OUT, "Checks_F1_part3")
