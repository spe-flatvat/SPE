"""Analytic (not simulated) comparison: N3 household cash change x per-cell MPC vs x generic MPC (0.72).
usage: python3 Cell_MPC_Analytic.py INIT_JSON TRACE_DIR_ROOT OUT_CSV   (TRACE_DIR_ROOT = .../traces/COMMON_05)"""
import csv, json, sys
from pathlib import Path
init, root, out = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
cells = json.load(open(init))["household"]["income_cells"]
rows = []
for run in sorted(root.glob("C_*")):
    t = json.load(open(run / "C4_Fiscal_Trace.json"))["cells"]
    for y in (2030, 2033, 2035, 2040, 2055):
        cs = [c for c in t if c["year"] == y]
        cash = sum(c["cash_delta_trn"] for c in cs)
        cellc = sum(c["cash_delta_trn"]*cells[c["cell"]]["mpc"] for c in cs)
        pos = sum(c["cash_delta_trn"] for c in cs if c["cash_delta_trn"] > 0)
        neg = sum(c["cash_delta_trn"] for c in cs if c["cash_delta_trn"] < 0)
        rows.append(dict(run=run.name, year=y, household_cash_delta_trn=cash, gains_trn=pos, losses_trn=neg,
                         consumption_at_generic_072_trn=0.72*cash, consumption_at_cell_mpc_trn=cellc,
                         difference_cell_minus_generic_trn=cellc-0.72*cash,
                         effective_mpc=(cellc/cash if abs(cash) > 1e-9 else None)))
with open(out, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for r in rows: print(r["run"], r["year"], round(r["household_cash_delta_trn"],2), round(r["gains_trn"],2), round(r["losses_trn"],2), round(r["consumption_at_generic_072_trn"],2), round(r["consumption_at_cell_mpc_trn"],2), None if r["effective_mpc"] is None else round(r["effective_mpc"],3))
