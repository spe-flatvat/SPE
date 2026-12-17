"""Compare my own re-execution of the delivered runner (native output) with the delivered ledgers, series by series.
Usage: Compare_Rerun_B11.py T OUT WORKDIR [WORKDIR...]   (each WORKDIR contains native/<mode>__<route>/Annual_BASE.csv ...)"""
import sys, os, glob, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from Common import *
T, OUT, WORKS = sys.argv[1], sys.argv[2], sys.argv[3:]
rows = []; cells = 0; worst = 0.0
for W in WORKS:
    for nd in sorted(glob.glob(f"{W}/native/*")):
        tag = os.path.basename(nd); mode, route = tag.split("__", 1)
        if not os.path.exists(f"{nd}/Validation.json"): rec(f"RR-{tag}", "native run finished", "FAIL", None, "no Validation.json"); continue
        NA = pd.read_csv(f"{nd}/Annual_BASE.csv"); NF = pd.read_csv(f"{nd}/Fiscal_BASE.csv")
        NA = NA[NA.scenario == "BASE"]; NF = NF[NF.scenario == "BASE"]
        for risk in sorted(NA.risk_case.unique()):
            na = NA[NA.risk_case == risk].sort_values(["policy", "year"]).reset_index(drop=True)
            da = pd.read_csv(f"{T}/Annual/{route}__{mode}__{risk}.csv").sort_values(["policy", "year"]).reset_index(drop=True)
            di = pd.read_csv(f"{T}/Investment/{mode}__{route}__{risk}.csv").sort_values(["policy", "year"]).reset_index(drop=True)
            df = pd.read_csv(f"{T}/Fiscal/{mode}__{route}__{risk}.csv")
            nf = NF[NF.risk_case == risk]
            n_c = 0; mx = 0.0; bad = []
            def cmp(name, a, b):
                global cells
                nonlocal_n = 0
                ok, m, n = close(a, b, 1e-9, 1e-12)
                return ok, m, n
            alias = {"native_consumption_proxy_before_allocation": "consumption_real_trn", "native_investment_proxy_before_allocation": "investment_real_trn"}
            skip = set(alias.values()) if mode == "B113_reallocation" else set()   # native C and I are pre-allocation values; delivered C and I are post-allocation
            for dc, nc in alias.items():
                if mode == "B113_reallocation" and dc in da.columns:
                    ok, m, n = close(da[dc], na[nc], 1e-9, 1e-12); n_c += n; mx = max(mx, m)
                    if not ok: bad.append(("Annual", dc, m))
            for c in da.columns:   # Annual shared columns
                if c in skip: continue
                if c in na.columns and pd.api.types.is_numeric_dtype(da[c]) and pd.api.types.is_numeric_dtype(na[c]):
                    ok, m, n = close(da[c], na[c], 1e-9, 1e-12); n_c += n; mx = max(mx, m)
                    if not ok: bad.append(("Annual", c, m))
            for c in di.columns:   # Investment: native columns carry the b5_b10_ prefix
                k = "b5_b10_" + c
                if k in na.columns and pd.api.types.is_numeric_dtype(di[c]) and pd.api.types.is_numeric_dtype(na[k]):
                    ok, m, n = close(di[c], na[k], 1e-9, 1e-12); n_c += n; mx = max(mx, m)
                    if not ok: bad.append(("Investment", c, m))
            kf = ["policy", "year", "scope"]
            a = df.sort_values(kf).reset_index(drop=True); b = nf.sort_values(kf).reset_index(drop=True)
            for c in a.columns:
                if c in b.columns and c not in kf and pd.api.types.is_numeric_dtype(a[c]) and pd.api.types.is_numeric_dtype(b[c]):
                    ok, m, n = close(a[c], b[c], 1e-9, 1e-12); n_c += n; mx = max(mx, m)
                    if not ok: bad.append(("Fiscal", c, m))
            rows.append(dict(tag=tag, risk=risk, rows=len(na), cells_compared=n_c, max_abs_diff=mx, mismatches=len(bad)))
            rec(f"RR-{tag}-{risk}", "re-executed native output equals delivered ledgers (Annual/Investment/Fiscal shared columns)", "PASS" if not bad else "FAIL", mx, f"cells={n_c} {bad[:3]}")
pd.DataFrame(rows).to_csv(f"{OUT}/Rerun_vs_Delivered_B11.csv", index=False)
rec("RR-TOTAL", "numeric cells compared (re-execution vs delivered)", "INFO", None, f"{sum(r['cells_compared'] for r in rows)} cells over {len(rows)} series-sets (3 policies each)")
save(OUT, "Checks_B11_rerun")
