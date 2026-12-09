"""Residual structure by mode, from the fixed C4.2 Annual CSVs (no recomputation).  Claude audit, 2026-12-09.

Usage: python3 Residual_By_Mode.py FIXED_C42_DIR OUT_CSV
One row per representative path x mode x policy x year (2026-2055).  Signed ratios are left blank when |cash input| <= 1e-9
(denominator zero) and must be read with care when sources of opposite sign cancel (N3 cash input mixes tax, VAT, pension, estate).
"""
import csv
import sys
from pathlib import Path

FIXED, OUT = Path(sys.argv[1]), Path(sys.argv[2])
REPS = {("C", "NEGATIVE_M05"), ("C", "BASE_1PCT"), ("A", "NEGATIVE_M05")}
MODES = ["COMMON_FLAT", "COMMON_CELL", "STAT_FLAT", "STAT_CELL"]
rows = []
for mode in MODES:
    for cond in "AC":
        for x in csv.DictReader(open(FIXED / f"Annual_{mode}_{cond}.csv", encoding="utf-8")):
            if (x["condition"], x["path"]) not in REPS:
                continue
            ci, un, al = (float(x[k]) for k in ("c42_cash_input", "c42_cash_unallocated", "c42_cash_allocated"))
            den = abs(ci) > 1e-9
            rows.append(dict(condition=x["condition"], path=x["path"], mode=mode, policy=x["policy"], year=int(x["year"]),
                             cash_input_trn=ci, allocated_trn=al, unallocated_trn=un,
                             unallocated_over_input=(un / ci) if den else None,
                             effective_mpc_signed_ratio=float(x["c42_effective_mpc"]) if x["c42_effective_mpc"] else None,
                             weighted_cash_trn=float(x["c42_weighted_cash"]), cell_reweighting_trn=float(x["c42_cell_reweighting"]),
                             real_gdp_trn=float(x["real_gdp_trn"])))
rows.sort(key=lambda r: (r["condition"], r["path"], r["mode"], r["policy"], r["year"]))
with open(OUT, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
print(len(rows), "rows")
