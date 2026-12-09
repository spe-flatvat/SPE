"""Build Sensitivity.csv from the audit-variant C4.2 runs (Claude audit, 2026-12-09).

Usage: python3 Sensitivity_Build.py RUN_OUT_DIR OUT_CSV
RUN_OUT_DIR holds the C4.2 launcher output (Annual_<CASE>__<CN|CB|AN>.csv for variants, Annual_COMMON_CELL_<A|C>.csv and
Annual_COMMON_FLAT_<A|C>.csv for references).  Values are real model outputs of the isolated C4.2 runner (not arithmetic).
Rows: representative path x case x policy x year (2026, 2035, 2045, 2055) plus a cumulative 2026-2055 row.
Delta columns compare each case with COMMON_CELL (the C4.2 reference) and COMMON_FLAT (fixed control).
Units: trillion yen; nominal for cash and fiscal, 2026-real for GDP, consumption and C targets.
Effective MPC is blank when |cash input| <= 1e-9 and is a signed-cash ratio, not an estimated MPC.
"""
import csv
import sys
from pathlib import Path

RUN, OUT = Path(sys.argv[1]), Path(sys.argv[2])
REPS = {"CN": ("C", "NEGATIVE_M05"), "CB": ("C", "BASE_1PCT"), "AN": ("A", "NEGATIVE_M05")}
VARIANTS = ["AINKIND", "ASTAT_E", "ASTAT_P", "AVATNET", "AMIN", "ARM060", "ARM080"]
FOCUS = (2026, 2035, 2045, 2055)
M = ["c42_cash_input", "c42_cash_unallocated", "c42_cash_allocated", "c42_effective_mpc", "c42_weighted_cash",
     "c42_cell_reweighting", "c42_consumption_target_real", "c42_filtered_c_real", "real_gdp_trn", "consumption_real_trn",
     "tax_revenue_trn", "pb", "desired_real_trn", "unmet_demand_real_trn", "binding"]
D = ["c42_cash_unallocated", "c42_cell_reweighting", "c42_consumption_target_real", "c42_filtered_c_real", "real_gdp_trn",
     "consumption_real_trn", "tax_revenue_trn", "pb"]


def load(path, rep):
    cond, p = REPS[rep]
    out = {}
    for x in csv.DictReader(open(path, encoding="utf-8")):
        if x["path"] == p and x["condition"] == cond:
            out[(x["policy"], int(x["year"]))] = x
    return out


def num(x, k):
    v = x.get(k, "")
    return float(v) if v not in ("", None) else None


rows = []
for rep, (cond, p) in REPS.items():
    cases = {"COMMON_FLAT": load(RUN / f"Annual_COMMON_FLAT_{cond}.csv", rep), "COMMON_CELL": load(RUN / f"Annual_COMMON_CELL_{cond}.csv", rep)}
    for v in VARIANTS:
        cases[v] = load(RUN / f"Annual_{v}__{rep}.csv", rep)
    for case, tab in cases.items():
        for pol in ("SQ", "F", "N3"):
            cum = {k: 0. for k in M if k not in ("c42_effective_mpc", "binding")}
            cumd = {("cell", k): 0. for k in D}
            cumd.update({("flat", k): 0. for k in D})
            for y in range(2026, 2056):
                x = tab[(pol, y)]
                rc, rf = cases["COMMON_CELL"][(pol, y)], cases["COMMON_FLAT"][(pol, y)]
                for k in cum:
                    cum[k] += num(x, k) or 0.
                for k in D:
                    cumd[("cell", k)] += (num(x, k) or 0.) - (num(rc, k) or 0.)
                    cumd[("flat", k)] += (num(x, k) or 0.) - (num(rf, k) or 0.)
                if y in FOCUS:
                    row = dict(rep=rep, condition=cond, path=p, case=case, policy=pol, year=y)
                    for k in M:
                        row[k] = num(x, k)
                    for k in D:
                        row["d_cell_" + k] = (num(x, k) or 0.) - (num(rc, k) or 0.)
                    for k in D:
                        row["d_flat_" + k] = (num(x, k) or 0.) - (num(rf, k) or 0.)
                    rows.append(row)
            row = dict(rep=rep, condition=cond, path=p, case=case, policy=pol, year="cum_2026_2055")
            for k in M:
                row[k] = cum.get(k)
            for k in D:
                row["d_cell_" + k] = cumd[("cell", k)]
                row["d_flat_" + k] = cumd[("flat", k)]
            rows.append(row)
with open(OUT, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
print(len(rows), "rows")
