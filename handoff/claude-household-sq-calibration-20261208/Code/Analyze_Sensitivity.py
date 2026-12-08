"""Tabulate candidate-vs-control effects from the three Calib_Run outputs.
usage: python3 Analyze_Sensitivity.py RUN_ROOT OUTDIR   (RUN_ROOT holds out_rep_C_NEG, out_rep_C_BASE, out_rep_A_NEG)"""
import csv, json, sys
from pathlib import Path

root, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
REPS = {"C_NEG": ("C", "NEGATIVE_M05"), "C_BASE": ("C", "BASE_1PCT"), "A_NEG": ("A", "NEGATIVE_M05")}
METRICS = ["real_gdp_trn", "nominal_gdp_trn", "consumption_real_trn", "household_resource_nominal_trn", "gross_income",
           "income_tax", "consumption_tax", "tax_revenue_trn", "pb", "conditional_debt", "real_wage_proxy_man"]
CONTROL = "COMMON_05"
rows, gap = [], []
for rep, (cond, path) in REPS.items():
    data = {}
    for r in csv.DictReader(open(root / f"out_rep_{rep}" / "deliver" / f"Annual_{path}.csv")):
        if r["condition"] == cond:
            data[(r["mode"], r["policy"], int(r["year"]))] = r
    modes = sorted({k[0] for k in data if k[0] not in ("OFF", "BOTH")})
    num = lambda r, k: float(r[k]) if r[k] not in ("", None) else float("nan")
    for m in modes:
        for pol in ("SQ", "F", "N3"):
            for y in (2030, 2040, 2055):
                a, c = data[(m, pol, y)], data[(CONTROL, pol, y)]
                row = dict(rep=rep, condition=cond, path=path, mode=m, policy=pol, year=y)
                for k in METRICS:
                    row["control_" + k] = num(c, k); row["delta_" + k] = num(a, k) - num(c, k)
                rows.append(row)
        for y in (2030, 2040, 2055):
            g = lambda mode: num(data[(mode, "N3", y)], "real_gdp_trn") - num(data[(mode, "SQ", y)], "real_gdp_trn")
            gp = lambda mode: num(data[(mode, "N3", y)], "pb") - num(data[(mode, "SQ", y)], "pb")
            gap.append(dict(rep=rep, mode=m, year=y, n3_minus_sq_real_gdp=g(m), control_gap=g(CONTROL), gap_change=g(m) - g(CONTROL),
                            n3_minus_sq_pb=gp(m), control_pb_gap=gp(CONTROL), pb_gap_change=gp(m) - gp(CONTROL)))
def write(name, rs):
    with open(out / name, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rs[0])); w.writeheader(); w.writerows(rs)
write("Sensitivity_Effects_vs_Control.csv", rows)
write("Sensitivity_N3_SQ_Gap_Change.csv", gap)
print(len(rows), "effect rows;", len(gap), "gap rows")

# ---- interaction check: combined candidate vs sum of its single-parameter effects (2055)
inter = []
SETS = {"C_STAT_COMBO": ["C_UPL107", "C_ALPHA06", "C_SHARE052"],
        "C_STAT_COMBO_MPC065": ["C_UPL107", "C_ALPHA06", "C_SHARE052", "C_MPC065"]}
for rep in REPS:
    for combo, parts in SETS.items():
        for pol in ("SQ", "F", "N3"):
            for k in ("real_gdp_trn", "tax_revenue_trn", "pb"):
                sel = lambda m: next(r for r in rows if r["rep"] == rep and r["mode"] == m and r["policy"] == pol and r["year"] == 2055)["delta_" + k]
                s = sum(sel(p) for p in parts); c = sel(combo)
                inter.append(dict(rep=rep, combo=combo, policy=pol, metric=k, year=2055, combined=c, sum_of_singles=s, interaction=c - s))
write("Sensitivity_Interactions.csv", inter)

# ---- C5 decomposition of the policy-minus-SQ GDP gap per candidate (N3 and F, 2040 and 2055)
c5 = []
for rep, (cond, path) in REPS.items():
    for r in csv.DictReader(open(root / f"out_rep_{rep}" / "deliver" / f"C5_{path}.csv")):
        if r["condition"] == cond and r["policy"] in ("N3", "F") and r["year"] in ("2040", "2055", "2040.0", "2055.0") and r["mode"] not in ("OFF", "BOTH"):
            c5.append(dict(rep=rep, mode=r["mode"], policy=r["policy"], year=int(float(r["year"])), real_gdp_trn=r["real_gdp_trn"],
                           total_vs_SQ=r["total_vs_SQ"], supply_side_core=r["supply_side_core"], supply_absorbed=r["supply_absorbed"],
                           demand_C=r["demand_C"], demand_I=r["demand_I"], demand_other=r["demand_other"], headroom=r["headroom"], binding=r["binding"]))
write("C5_Candidate_Decomposition.csv", c5)
