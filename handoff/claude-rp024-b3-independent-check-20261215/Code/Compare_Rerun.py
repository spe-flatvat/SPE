"""Compare native re-execution raw output with the fixed B3 delivered CSVs (same-runner reproduction, NOT an independent implementation).
Usage: python3 -I Compare_Rerun.py DELIVERED_DIR RAW_DIR OUT_DIR   (RAW_DIR contains BASE/ FACILITY/ FEEDBACK/ native outputs)
Declared tolerance: abs 1e-6 + rel 1e-9 (delivered CSV precision ~12 significant digits)."""
import csv, sys, json
from pathlib import Path
from collections import Counter
D = Path(sys.argv[1]); R = Path(sys.argv[2]); OUT = Path(sys.argv[3]); OUT.mkdir(parents=True, exist_ok=True)
ATOL, RTOL = 1e-6, 1e-9
rd = lambda p: list(csv.DictReader(open(p, encoding="utf-8")))
fl = lambda x: None if x in ("", None) else float(x)
COLS = ["real_gdp_trn", "nominal_gdp_trn", "desired_real_trn", "supply_potential_real_trn", "unmet_demand_real_trn", "capital_policy_stock_real_trn",
        "capital_service_real_trn", "investment_real_trn", "consumption_real_trn", "tax_revenue_trn", "gg_pb", "central_debt", "central_uncovered_need",
        "central_interest_paid", "central_assets", "household_resource_nominal_trn", "backlog_real_trn", "public_reconstruction_nominal_trn", "implicit_gdp_deflator"]
K = lambda r: (r["condition"], r["path"], r["risk_case"], r["policy"], int(r["year"]))
summary = []; diffrows = []
for m in ("BASE", "FACILITY", "FEEDBACK"):
    rawp = R / m / f"Annual_{m}.csv"
    if not rawp.exists(): summary.append(dict(model=m, status="NOT_RUN")); continue
    raw = {K(r): r for r in rd(rawp)}; dl = {K(r): r for r in rd(D / f"Annual_{m}.csv")}
    keys = sorted(set(raw) & set(dl)); series = sorted({k[:4] for k in keys})
    n = bad = 0; mx = 0.; worst = None
    for k in keys:
        for c in COLS:
            if c not in raw[k] or c not in dl[k]: continue
            a, b = fl(raw[k][c]), fl(dl[k][c])
            if a is None and b is None: continue
            n += 1; d = abs((a or 0) - (b or 0))
            if d > mx: mx, worst = d, (k, c, a, b)
            if d > ATOL + RTOL * max(abs(a or 0), abs(b or 0)):
                bad += 1; diffrows.append(dict(model=m, key="|".join(map(str, k)), column=c, rerun=a, fixed=b, absdiff=d))
        a = raw[k].get("resolution_converged"); b = dl[k]["converged"]
        n += 1; bad += (a == "True") != (b == "True")
    # fiscal
    fisc = {"bad": 0, "n": 0}
    if m != "BASE":
        rawf = rd(R / m / f"Fiscal_{m}.csv")
        for s in ("CENTRAL", "GENERAL_GOVERNMENT", "LOCAL", "SOCIAL_SECURITY"):
            dd = {K(r): r for r in rd(D / f"Fiscal_{m}_{s}.csv")}
            for r in rawf:
                if r["scope"] != s: continue
                k = K(r)
                if k not in dd: continue
                for c, v in r.items():
                    if c in ("scenario", "condition", "path", "risk_case", "policy", "year", "scope") or c not in dd[k]: continue
                    a, b = fl(v), fl(dd[k][c])
                    if a is None and b is None: continue
                    fisc["n"] += 1
                    if abs((a or 0) - (b or 0)) > ATOL + RTOL * max(abs(a or 0), abs(b or 0)): fisc["bad"] += 1
    summary.append(dict(model=m, status="RUN", series=len(series), years=len(keys), cells=n, mismatch=bad, max_abs_diff=mx, worst=str(worst), fiscal_cells=fisc["n"], fiscal_mismatch=fisc["bad"]))
json.dump(summary, open(OUT / "Rerun_Compare_Summary.json", "w"), ensure_ascii=False, indent=1)
with open(OUT / "Rerun_Compare_Diffs.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["model", "key", "column", "rerun", "fixed", "absdiff"]); w.writeheader(); w.writerows(diffrows)
for s in summary: print(s)
