"""F policy transmission accounting from the FIXED C4.2 outputs (no new macro run).
Usage: python3 -I F_Transmission.py C42_FIXED_DIR RESULTS_DIR
Reads Annual_NONE_{A,C}.csv, C5_NONE_{A,C}.csv (fixed, cd7590c2) and RESULTS_DIR/F_Trace_Selected.csv.
Writes F_Transmission_Annual.csv and F_Transmission_Summary.csv."""
import csv
import sys
from pathlib import Path

FIX, RES = Path(sys.argv[1]), Path(sys.argv[2])
fl = lambda x: float(x) if x not in ("", None) else 0.0
REPS = [("C", "NEGATIVE_M05"), ("C", "BASE_1PCT"), ("A", "NEGATIVE_M05")]
A, C5 = {}, {}
for cond in "AC":
    for r in csv.DictReader(open(FIX / f"Annual_NONE_{cond}.csv", encoding="utf-8")):
        A[(cond, r["path"], r["policy"], int(r["year"]))] = r
    for r in csv.DictReader(open(FIX / f"C5_NONE_{cond}.csv", encoding="utf-8")):
        C5[(cond, r["path"], r["policy"], int(r["year"]))] = r
T = {(r["path"], int(r["year"])): r for r in csv.DictReader(open(RES / "F_Trace_Selected.csv", encoding="utf-8"))}
rows = []
for cond, path in REPS:
    key = f"{cond}_{path}"
    for y in range(2026, 2056):
        f, s, n = (A[(cond, path, p, y)] for p in ("F", "SQ", "N3"))
        c5 = C5[(cond, path, "F", y)]
        t = T[(key, y)]
        d = lambda k, a=f, b=s: fl(a[k]) - fl(b[k])
        pb_cost = -d("pb")
        vat_loss = -fl(t["VAT_F_minus_current_SQ_trn"])
        price, biz = fl(t["household_direct_price_benefit_trn"]), fl(t["business_total_fixed_volume_benefit_trn"])
        infl = fl(f["nominal_gdp_trn"]) / fl(f["real_gdp_trn"])
        traced_biz = fl(t["household_wage_allocation_trn"]) + fl(t["VAT_induced_investment_trn"]) * infl
        rows.append(dict(
            path=key, year=y,
            d_real_gdp_F_minus_SQ=d("real_gdp_trn"), d_nominal_gdp_F_minus_SQ=d("nominal_gdp_trn"), d_consumption_real_F_minus_SQ=d("consumption_real_trn"),
            d_tax_revenue_F_minus_SQ=d("tax_revenue_trn"), d_consumption_tax_F_minus_SQ=d("consumption_tax"), d_pb_F_minus_SQ=d("pb"),
            d_conditional_debt_F_minus_SQ=d("conditional_debt"), pb_cost_F_vs_SQ=pb_cost,
            d_real_gdp_N3_minus_SQ=d("real_gdp_trn", n, s), d_pb_N3_minus_SQ=d("pb", n, s),
            c5_total_vs_SQ=fl(c5["total_vs_SQ"]), c5_demand_C=fl(c5["demand_C"]), c5_demand_I=fl(c5["demand_I"]), c5_demand_other=fl(c5["demand_other"]),
            c5_supply_side_core=fl(c5["supply_side_core"]), c5_supply_absorbed=fl(c5["supply_absorbed"]), c5_headroom=fl(c5["headroom"]),
            potential_real=fl(c5["potential"]), desired_real=fl(c5["desired"]), unmet_demand_real=fl(c5["unmet"]), binding=int(fl(c5["binding"])),
            vat_revenue_loss_trace=vat_loss, vat_household_price_benefit=price, vat_business_fixed_volume_benefit=biz,
            vat_input_cost_release=fl(t["total_input_cost_release_trn"]),
            vat_bridge_residual_H1=vat_loss - price - biz, vat_bridge_residual_H2=vat_loss - price - biz - fl(t["total_input_cost_release_trn"]),
            business_benefit_traced_to_demand=traced_biz, business_benefit_not_traced=biz - traced_biz,
            business_benefit_traced_share=(traced_biz / biz) if biz else 0.0,
            induced_investment_real=fl(t["VAT_induced_investment_trn"]), wage_allocation=fl(t["household_wage_allocation_trn"]),
            cash_C=fl(t["C_cash_trn"]), A_relief=fl(t["A_relief_trn"]), B_used=fl(t["B_used_trn"]), C_demand_real_trace=fl(t["C_demand_real_trn"]),
            education_total_cost=fl(t["education_total_cost_trn"]), education_bond_issue=fl(t["bond_issue_trn"]),
            unassigned_funding_total=fl(t["total_unassigned_funding_trn"]), unassigned_education_cash=fl(t["education_unassigned_cash_finance_trn"]),
            c42_cash_input=fl(f["c42_cash_input"]), c42_cash_unallocated=fl(f["c42_cash_unallocated"]),
            trigger_mode=t["trigger_mode"], trigger_assessed_growth=fl(t["trigger_assessed_growth"]) if y == 2035 else "",
            f_investment_column_in_annual=fl(f["investment_real_trn"]), sq_investment_column_in_annual=fl(s["investment_real_trn"]),
            gdp_gain_per_pb_cost=(d("real_gdp_trn") / pb_cost) if pb_cost > 1e-9 else ""))
with open(RES / "F_Transmission_Annual.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow({k: (f"{v:.9f}" if isinstance(v, float) else v) for k, v in r.items()})
# summary: key years and 2026-2055 cumulative
S = []
KEY = (2030, 2035, 2040, 2045, 2055)
SUMCOLS = ["d_real_gdp_F_minus_SQ", "d_consumption_real_F_minus_SQ", "pb_cost_F_vs_SQ", "d_consumption_tax_F_minus_SQ", "unmet_demand_real", "vat_revenue_loss_trace",
           "vat_household_price_benefit", "vat_business_fixed_volume_benefit", "business_benefit_traced_to_demand", "business_benefit_not_traced",
           "unassigned_funding_total", "c5_demand_C", "c5_demand_I", "c5_demand_other", "c5_supply_side_core", "c5_supply_absorbed"]
for key in sorted({r["path"] for r in rows}):
    R = [r for r in rows if r["path"] == key]
    for y in KEY:
        r = [x for x in R if x["year"] == y][0]
        S.append(dict(path=key, period=str(y), **{c: r[c] for c in SUMCOLS}, binding=r["binding"]))
    S.append(dict(path=key, period="2026-2055_cumulative", **{c: sum(x[c] for x in R) for c in SUMCOLS}, binding=sum(x["binding"] for x in R)))
with open(RES / "F_Transmission_Summary.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(S[0]), lineterminator="\n")
    w.writeheader()
    for r in S:
        w.writerow({k: (f"{v:.6f}" if isinstance(v, float) else v) for k, v in r.items()})
for r in S:
    if r["period"] in ("2055", "2026-2055_cumulative"):
        print(r["path"], r["period"], {k: round(v, 1) for k, v in r.items() if isinstance(v, float)})
