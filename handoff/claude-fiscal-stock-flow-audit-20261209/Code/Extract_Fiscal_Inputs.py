"""Extract the fiscal inputs used by the overlay from isolated C4.2 runs (Claude fiscal audit, 2026-12-09).

Usage: python3 Extract_Fiscal_Inputs.py RUNTIME_DIR OUT_DIR
RUNTIME_DIR = scratch/<stamp>/runtime of a C4.2 launcher run (holds COMMON_CELL, COMMON_FLAT, NONE with gfs/ and traces/).
Writes Fiscal_Inputs_GFS.csv (sector-level GFS annual rows, selected columns) and Fiscal_Inputs_N3_Partial.csv
(the N3-internal stock-flow trace 'partial', a separate account from the GFS conditional account).
Only the three representative paths are kept: C/NEGATIVE_M05, C/BASE_1PCT, A/NEGATIVE_M05.
"""
import csv
import json
import sys
from pathlib import Path

RUN, OUT = Path(sys.argv[1]), Path(sys.argv[2])
REPS = {("C", "NEGATIVE_M05"), ("C", "BASE_1PCT"), ("A", "NEGATIVE_M05")}
MODES = ["COMMON_CELL", "COMMON_FLAT", "NONE"]
PATHS = ["NEGATIVE_M05", "BASE_1PCT"]
COLS = ["nominal_gdp", "primary_revenue", "primary_expenditure", "pb", "interest_paid", "interest_received", "net_interest", "balance",
        "borrowing_rate", "asset_yield", "conditional_opening_debt", "conditional_opening_assets", "conditional_interest_paid",
        "conditional_interest_received", "conditional_net_interest", "conditional_balance", "conditional_accrual_need",
        "conditional_net_issuance", "conditional_new_issuance_cap", "conditional_uncovered_accrual_need", "conditional_refunding",
        "conditional_gross_issue", "conditional_gross_redemption", "conditional_debt", "conditional_assets", "conditional_net_debt",
        "conditional_asset_acquisition", "conditional_asset_disposal", "conditional_debt_sfa", "conditional_asset_sfa",
        "transfer_in", "transfer_out", "gross_fixed_capital", "actual_debt", "actual_assets"]
rows = []
for mode in MODES:
    for gdir in sorted((RUN / mode / "gfs").iterdir()):
        path, _, rest = gdir.name.partition("_COMMON_05_")
        policy = rest
        for x in csv.DictReader(open(gdir / "Annual.csv", encoding="utf-8")):
            if (x["condition"], path) in REPS:
                rows.append(dict(mode=mode, condition=x["condition"], path=path, policy=policy, scope=x["scope"], year=int(x["year"]),
                                 **{c: x.get(c, "") for c in COLS}))
rows.sort(key=lambda r: (r["mode"], r["condition"], r["path"], r["policy"], r["scope"], r["year"]))
with open(OUT / "Fiscal_Inputs_GFS.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
part = []
for mode in ["COMMON_CELL", "COMMON_FLAT", "NONE"]:
    for cond in "AC":
        for path in PATHS if True else []:
            if (cond, path) not in REPS:
                continue
            f = RUN / mode / "traces" / "COMMON_05" / f"{cond}_{path}" / "C4_Fiscal_Trace.json"
            if not f.exists():
                continue
            for r in json.loads(f.read_text())["partial"]:
                keep = {k: r[k] for k in ("year", "PB_trn", "interest_trn", "SFA_trn", "debt_begin_trn", "debt_end_trn", "assets_begin_trn",
                                           "assets_end_trn", "new_cash_borrowing_trn", "cash_debt_redemption_trn", "asset_draw_trn",
                                           "asset_addition_trn", "assumed_gross_issue_trn", "assumed_gross_redemption_trn",
                                           "rollover_share", "net_debt_cash_only_trn") if k in r}
                part.append(dict(mode=mode, condition=cond, path=path, **keep))
with open(OUT / "Fiscal_Inputs_N3_Partial.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(part[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(part)
print(len(rows), "GFS rows;", len(part), "N3 partial rows")
