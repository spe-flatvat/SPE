"""Arithmetic (NOT a GDP recomputation) decomposition of the cell-MPC effect of each allocation candidate.

Usage: python3 Channel_Arithmetic.py KEYS_CSV CELLS_CSV BRIDGE_CSV DEFLATOR OUT_CSV
Target effect (real trn) = domestic_share * sum_i (mpc_i - flat_mpc) * amount_i / deflator, before the lambda_C partial adjustment.
Amounts come from Cash_Source_Bridge.csv (N3, COMMON_CELL, C NEGATIVE_M05); in-kind amounts per cell come from the fixed Cells CSV.
"""
import csv
import sys

keys = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))
cells = {(r["policy"], int(r["year"]), int(r["cell"])): r for r in csv.DictReader(open(sys.argv[2], encoding="utf-8"))}
bridge = [r for r in csv.DictReader(open(sys.argv[3], encoding="utf-8"))
          if r["condition"] == "C" and r["path"] == "NEGATIVE_M05" and r["mode"] == "COMMON_CELL" and r["policy"] == "N3"]
d, dom, flat = float(sys.argv[4]), 0.8, 0.72
out = []
for year in (2035, 2045, 2055):
    amt = {r["source_id"]: float(r["macro_cash_trn"]) for r in bridge if int(r["year"]) == year}
    mpc = [float(k["mpc"]) for k in keys]
    def eff(amount_by_cell):
        return dom * sum((m - flat) * a for m, a in zip(mpc, amount_by_cell)) / d
    inkind = [.7 * float(cells[("N3", year, i)]["in_kind"]) for i in range(len(keys))]
    rows = [
        ("inkind_cell_exact", "N6", inkind),
        ("dividend_key_F", "N7", [amt["N7"] * float(k["key_F_financial_income"]) for k in keys]),
        ("pension_key_E_elderly", "N8", [amt["N8"] * float(k["key_E_elderly_households"]) for k in keys]),
        ("pension_key_P_pension_income", "N8", [amt["N8"] * float(k["key_P_pension_income"]) for k in keys]),
        ("pension_debit_key_F", "N9", [amt["N9"] * float(k["key_F_financial_income"]) for k in keys]),
        ("estate_if_allocated_by_income_key_NOT_RECOMMENDED", "N10", [amt["N10"] * float(k["key_VATincome_C42"]) for k in keys]),
    ]
    for name, sid, vec in rows:
        out.append(dict(year=year, candidate=name, source_id=sid, amount_trn=sum(vec), key_weighted_mean_mpc=(sum(m * a for m, a in zip(mpc, vec)) / sum(vec)) if abs(sum(vec)) > 1e-12 else None,
                        arithmetic_target_effect_real_trn=eff(vec)))
with open(sys.argv[5], "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(out)
for r in out:
    if r["year"] == 2055:
        print(r["candidate"], round(r["amount_trn"], 3), None if r["key_weighted_mean_mpc"] is None else round(r["key_weighted_mean_mpc"], 3), round(r["arithmetic_target_effect_real_trn"], 3))
