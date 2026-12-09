"""Check that the extracted fiscal inputs equal the fixed C4.2 / capital-recovery released outputs.
Usage: python3 -I Verify_Inputs_Against_Fixed.py RESULTS_DIR C42_FIXED_DIR OUT_JSON"""
import csv
import json
import sys
from pathlib import Path

RES, FIX, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
G = {(r["mode"], r["condition"], r["path"], r["policy"], r["scope"], int(r["year"])): r for r in csv.DictReader(open(RES / "Fiscal_Inputs_GFS.csv", encoding="utf-8"))}
res, n = {}, 0
for mode in ("COMMON_CELL", "COMMON_FLAT", "NONE"):
    for cond in "AC":
        f = FIX / f"Annual_{mode}_{cond}.csv"
        err = {k: 0.0 for k in ("pb", "conditional_debt", "conditional_balance", "partial_redemption")}
        cnt = 0
        for r in csv.DictReader(open(f, encoding="utf-8")):
            key = (mode, r["condition"], r["path"], r["policy"], "GENERAL_GOVERNMENT", int(r["year"]))
            if key not in G:
                continue
            g = G[key]
            cnt += 1
            for k in ("pb", "conditional_debt", "conditional_balance"):
                err[k] = max(err[k], abs(float(r[k]) - float(g[k])))
            # partial_redemption is N3-only and lives in the trace, not in the GFS rows
        res[f"{mode}_{cond}"] = dict(rows_compared=cnt, max_abs_diff={k: v for k, v in err.items() if k != "partial_redemption"})
        n += cnt
ok = all(max(v["max_abs_diff"].values()) < 1e-6 and v["rows_compared"] > 0 for v in res.values())
OUT.write_text(json.dumps(dict(ok=ok, total_rows=n, detail=res), indent=1), encoding="utf-8")
print("OK" if ok else "FAIL", n)
print(json.dumps(res)[:600])
