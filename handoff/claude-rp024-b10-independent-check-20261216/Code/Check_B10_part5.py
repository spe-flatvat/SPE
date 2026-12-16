"""Part 5: the data embedded in the static page (Data_*.js) against the source CSVs, all versions.
Usage: python3 -I Check_B10_part5.py TARGET_DIR B101 B102 B103 B104 OUT"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from Common import *
T, D1, D2, D3, D4, OUT = sys.argv[1:7]
METRICS = ["real_gdp_trn","nominal_gdp_trn","price_index","inflation_pct","household_real_resources","production_capital","production_investment","tax_revenue_trn","gg_pb","central_interest_paid","central_debt","central_debt_pct","central_uncovered_need","supplemental_issue","resource_room_nominal_trn","backlog_real_trn","real_gdp_trn_vs_own_bg","real_gdp_trn_vs_sq_bg","real_gdp_trn_vs_b9"]
KEY = ["condition", "path", "risk_case", "policy", "year"]
def js(route):
    s = open(f"{T}/Data_{route}.js", encoding="utf-8").read(); i = s.index("="); return json.loads(s[i + 1:].strip().rstrip(";"))
src = {}
for r in PATHS:
    for m in ("OFF", "ON", "B9"): src[(r, m)] = pd.read_csv(f"{T}/Annual_{r}_{m}.csv")
b1 = pd.read_csv(f"{D1}/Annual_B10.csv"); b2 = pd.read_csv(f"{D2}/Annual_B102.csv"); b3 = pd.read_csv(f"{D3}/Annual_B103.csv"); b4 = pd.read_csv(f"{D4}/Annual_B104.csv"); b4o = pd.read_csv(f"{D4}/Annual_Controls_Sensitivity.csv"); b4o = b4o[b4o["mode"] == "OFF"]
older = {"B101": b1, "B102": b2, "B103": b3, "B104ON": b4, "B104OFF": b4o}
tot = 0
for route in PATHS:
    d = js(route)
    for ver, rows in d.items():
        df = pd.DataFrame(rows, columns=KEY + ["converged"] + METRICS)
        n = len(df)
        if ver in ("OFF", "ON", "B9"):
            s = src[(route, ver)].copy()
            if "converged" not in s: s["converged"] = True
            mg = df.merge(s, on=KEY, suffixes=("", "_s"))
            bad = 0; mx = 0; cells = 0
            for c in METRICS:
                if c + "_s" not in mg: 
                    bad += int(mg[c].notna().sum()); continue
                ok, m1, k = close(mg[c], mg[c + "_s"], atol=1e-9, rtol=1e-12); mx = max(mx, m1); cells += k
                nn = (mg[c].isna() != mg[c + "_s"].isna()).sum(); bad += int(nn) + (0 if ok else 1)
            tot += cells
            rec(f"U-{route}-{ver}", f"embedded page data = source CSV (19 metrics; {n} rows)", "PASS" if (bad == 0 and len(mg) == n) else "FAIL", mx, f"rows={n} merged={len(mg)} cells={cells} bad={bad}")
        else:
            o = older[ver]; sub = o[(o.path == df.path.iloc[0]) & (o.condition == df.condition.iloc[0])] if n else o
            mg = df.merge(sub, on=KEY, suffixes=("", "_s"))
            mx = 0; cells = 0; bad = 0
            for c in METRICS:
                if c + "_s" not in mg: continue
                ok, m1, k = close(mg[c], mg[c + "_s"], atol=1e-8, rtol=1e-10); mx = max(mx, m1); cells += k
                if not ok: bad += 1
            rec(f"U-{route}-{ver}", f"older-version page data = fixed source annual CSV ({n} rows; columns present in source only)", "PASS" if (bad == 0 and len(mg) == n) else ("INFO" if n == 0 else "FAIL"), mx, f"rows={n} merged={len(mg)} cells={cells} badcols={bad}")
rec("U-total", "cells compared between embedded data and source CSV (native versions)", "INFO", None, str(tot))
save(OUT, "Checks_part5")
