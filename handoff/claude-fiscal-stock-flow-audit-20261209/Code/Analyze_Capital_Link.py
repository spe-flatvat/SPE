"""Link of the capital-recovery fixed series (public purchases) to the fiscal / debt overlay. Usage: python3 -I Analyze_Capital_Link.py RESULTS_DIR CAPITAL_DIR"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

RES, CAP = Path(sys.argv[1]), Path(sys.argv[2])
fl = float
D = {}
for risk in ("BACKGROUND", "COMPOUND"):
    for cond in "AC":
        for r in csv.DictReader(open(CAP / f"Capital_Annual_{risk}_{cond}.csv", encoding="utf-8")):
            D[(risk, r["condition"], r["path"], r["policy"], int(r["year"]))] = r
S = {}
for r in csv.DictReader(open(RES / "Annual_Fiscal_Sensitivity.csv", encoding="utf-8")):
    if r["series"].startswith("CAPITAL_") and int(r["year"]) == 2055:
        S[(r["series"].split("_")[1], r["condition"], r["path"], r["policy"], r["variant"])] = r
rows = []
for (cond, path) in (("C", "NEGATIVE_M05"), ("C", "BASE_1PCT"), ("A", "NEGATIVE_M05")):
    for pol in ("SQ", "F", "N3"):
        c = {k: 0.0 for k in ("purchase", "dpb", "dtax", "dbal", "dnet_int")}
        for y in range(2026, 2056):
            a, b = D["COMPOUND", cond, path, pol, y], D["BACKGROUND", cond, path, pol, y]
            c["purchase"] += fl(a["government_purchase_nominal_trn"]) - fl(b["government_purchase_nominal_trn"])
            c["dpb"] += fl(a["pb"]) - fl(b["pb"])
            c["dtax"] += fl(a["tax_revenue_trn"]) - fl(b["tax_revenue_trn"])
            c["dbal"] += fl(a["conditional_balance"]) - fl(b["conditional_balance"])
            c["dnet_int"] += fl(a["conditional_net_interest"]) - fl(b["conditional_net_interest"])
        row = dict(condition=cond, path=path, policy=pol, cum_public_purchase_compound_minus_background=c["purchase"],
                   cum_d_primary_balance=c["dpb"], cum_d_tax_revenue=c["dtax"],
                   other_primary_items_residual=c["dpb"] - c["dtax"] + c["purchase"],
                   cum_d_conditional_net_interest=c["dnet_int"], cum_d_conditional_balance=c["dbal"],
                   conditional_balance_minus_pb_minus_interest_residual=c["dbal"] - c["dpb"] + c["dnet_int"])
        for v in ("A_DEFICIT_ONLY", "B_REDEEM_ALL", "C_ASSETS_ALL", "D_SPLIT_50"):
            a, b = S["COMPOUND", cond, path, pol, v], S["BACKGROUND", cond, path, pol, v]
            row[f"{v}_d_debt_2055"] = fl(a["debt_close"]) - fl(b["debt_close"])
            row[f"{v}_d_assets_2055"] = fl(a["assets_close"]) - fl(b["assets_close"])
            row[f"{v}_d_net_debt_2055"] = fl(a["net_debt"]) - fl(b["net_debt"])
            row[f"{v}_d_cum_unallocated_2055"] = fl(a["cum_unallocated_cash"]) - fl(b["cum_unallocated_cash"])
        rows.append(row)
with open(RES / "Capital_Fiscal_Link.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow({k: (f"{v:.6f}" if isinstance(v, float) else v) for k, v in r.items()})
for r in rows:
    print(r["condition"], r["path"], r["policy"], {k: round(v, 1) for k, v in r.items() if isinstance(v, float) and ("cum_" in k or "residual" in k or "2055" in k and k.startswith(("A_", "B_")))})
