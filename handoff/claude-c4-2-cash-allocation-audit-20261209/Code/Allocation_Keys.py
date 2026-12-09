"""Per-cell allocation keys for the C4.2 cash-allocation candidates (Claude audit, 2026-12-09).

Usage: python3 Allocation_Keys.py GRID_JSON OUT_CSV
GRID_JSON is the Grid.json staged by the C4.2 launcher (= handoff/chatgpt-n3-aligned-labor-baseline-20261123/BASE_SQ_UNCHANGED/
Component_Initialization.json 'household' block).  Source-share rules replicate N3_Components.step:
labour share .95(1-e)+.20e, financial share .05(1-e)+.10e, remainder = pension/other, e = elder_share.
Every key is normalised to sum to 1 over the 29 cells.
"""
import csv
import json
import sys

doc = json.load(open(sys.argv[1], encoding="utf-8"))
grid = doc["income_cells"] if "income_cells" in doc else doc["household"]["income_cells"]
lab = lambda e: .95 * (1 - e) + .20 * e
fsh = lambda e: .05 * (1 - e) + .10 * e
raw = {
    "key_VATincome_C42": [x["share"] * x["income_yen"] for x in grid],           # existing C4.2 VAT key
    "key_VATconsumption": [x["share"] * x["income_yen"] * x["apc"] for x in grid], # candidate: apc x income
    "key_medical_C42": [x["share"] for x in grid],                                # existing C4.2 medical key
    "key_E_elderly_households": [x["share"] * x["elder_share"] for x in grid],
    "key_F_financial_income": [x["share"] * x["income_yen"] * fsh(x["elder_share"]) for x in grid],
    "key_P_pension_income": [x["share"] * x["income_yen"] * (1 - lab(x["elder_share"]) - fsh(x["elder_share"])) for x in grid],
}
norm = {k: [v / sum(vs) for v in vs] for k, vs in raw.items()}
with open(sys.argv[2], "w", newline="", encoding="utf-8") as fh:
    cols = ["cell", "quintile", "group", "income_yen", "household_share", "elder_share", "mpc", "apc"] + list(norm)
    w = csv.DictWriter(fh, fieldnames=cols, lineterminator="\n")
    w.writeheader()
    for i, x in enumerate(grid):
        row = dict(cell=i, quintile=x["quintile"] + 1, group=x["group"], income_yen=x["income_yen"], household_share=x["share"],
                   elder_share=x["elder_share"], mpc=x["mpc"], apc=x["apc"])
        row.update({k: norm[k][i] for k in norm})
        w.writerow(row)
    mp = {k: sum(a * x["mpc"] for a, x in zip(norm[k], grid)) for k in norm}
    print("key-weighted mean cell MPC (flat comparison 0.72):", {k: round(v, 4) for k, v in mp.items()})
