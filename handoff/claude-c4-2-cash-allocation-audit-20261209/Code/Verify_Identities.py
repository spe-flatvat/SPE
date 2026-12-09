"""Independent identity checks on the audit-variant run outputs (Claude audit, 2026-12-09).

Usage: python3 Verify_Identities.py RUN_OUT_DIR OUT_JSON
For every Annual_*.csv row: (1) allocated + unallocated = cash input, (2) weighted cash = 0.72*cash input + cell reweighting
(generic MPC is 0.72 in all these cases), (3) effective MPC = weighted cash / cash input when |input| > 1e-9, (4) COMMON_FLAT has
effective MPC 0.72 and zero reweighting where cells carry a flat MPC, (5) values finite.
"""
import csv
import glob
import json
import math
import sys
from pathlib import Path

run = Path(sys.argv[1])
res = dict(files=0, rows=0, failures=[], max_abs_err={"alloc_plus_unalloc": 0., "weighted_identity": 0., "effective_mpc": 0.})
for path in sorted(glob.glob(str(run / "Annual_*.csv"))):
    res["files"] += 1
    for x in csv.DictReader(open(path, encoding="utf-8")):
        if x.get("c42_cash_input", "") == "":
            continue
        res["rows"] += 1
        ci, al, un, wc, cr = (float(x[k]) for k in ("c42_cash_input", "c42_cash_allocated", "c42_cash_unallocated", "c42_weighted_cash", "c42_cell_reweighting"))
        e1 = abs(al + un - ci)
        e2 = abs(wc - (0.72 * ci + cr))
        res["max_abs_err"]["alloc_plus_unalloc"] = max(res["max_abs_err"]["alloc_plus_unalloc"], e1)
        res["max_abs_err"]["weighted_identity"] = max(res["max_abs_err"]["weighted_identity"], e2)
        if abs(ci) > 1e-9 and x["c42_effective_mpc"] != "":
            e3 = abs(float(x["c42_effective_mpc"]) - wc / ci)
            res["max_abs_err"]["effective_mpc"] = max(res["max_abs_err"]["effective_mpc"], e3)
            if e3 > 1e-9:
                res["failures"].append((Path(path).name, x["policy"], x["year"], "effective_mpc", e3))
        if e1 > 1e-9 or e2 > 1e-9 or not all(math.isfinite(v) for v in (ci, al, un, wc, cr)):
            res["failures"].append((Path(path).name, x["policy"], x["year"], "identity", e1, e2))
        if "COMMON_FLAT" in path and abs(cr) > 1e-9:
            res["failures"].append((Path(path).name, x["policy"], x["year"], "flat_has_reweighting", cr))
res["ok"] = not res["failures"]
json.dump(res, open(sys.argv[2], "w"), indent=1)
print(res["files"], "files", res["rows"], "rows", "ok" if res["ok"] else f"{len(res['failures'])} failures", res["max_abs_err"])
