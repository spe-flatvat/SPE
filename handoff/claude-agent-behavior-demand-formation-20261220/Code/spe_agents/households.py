"""Household sector with income cells. Cells reused from the fixed model (Component_Initialization.json household.income_cells).
Base case = fixed MPC behaviour: realised consumption equals the fixed model's consumption level; saving is the explicit difference."""
import csv

def load_cells(path):
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    return [dict(cell=int(r["cell"]), share=float(r["share"]), income_yen=float(r["income_yen"]), mpc=float(r["mpc"]), apc=float(r["apc"])) for r in rows]

def cell_weights(cells):
    t = sum(c["share"] * c["income_yen"] for c in cells)
    return [c["share"] * c["income_yen"] / t for c in cells]

def incremental_consumption(cells, transfers_by_cell, flat_mpc=0.72):
    """Consumption response to *identified* cash changes via cell MPC (same rule as fixed Household.incidence, without VAT/medical channels)."""
    cons = 0.0; saved = 0.0
    for c, x in zip(cells, transfers_by_cell):
        cons += c["mpc"] * x; saved += (1 - c["mpc"]) * x
    return cons, saved

def wealth_adjusted_mpc(mpc, deposits_ratio, ref_ratio, slope):
    """Diagnostic interface only: MPC falls when liquid wealth/income is above the opening ratio (slope=0 -> fixed MPC)."""
    return min(1.0, max(0.0, mpc - slope * (deposits_ratio - ref_ratio)))
