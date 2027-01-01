#!/usr/bin/env python3
"""M-25f decomposition tables.  usage: tables.py RUNS_DIR M25E_RAW_DIR OUT_DIR
i033: expenditure decomposition of constant-price real GDP.  i034: firm investment, compound risk minus calm.
Only years accepted in both runs of a pair are used; a pair with a stopped run is reported as STOP, not filled."""
import sys
from itertools import permutations
from pathlib import Path

import pandas as pd

from gdp_decomp import PARTS, load
from firm_decomp import firm

runs, fixed, out = map(Path, sys.argv[1:4])
out.mkdir(parents=True, exist_ok=True)
REP = ["ZERO_SQ", "ZERO_N3", "M05_SQ", "M05_N3"]
CASES = ["ZERO_SQ", "ZERO_F", "ZERO_N3", "M05_SQ", "M05_F", "M05_N3"]


def path(variant, case):
    new = runs / ("X_%s_%s" % (variant, case))
    old = fixed / ("%s_%s" % (variant, case))
    p = new if (new / "Kernel_ON_Annual.csv").exists() else old
    return p if (p / "Kernel_ON_Annual.csv").exists() else None


def complete(frame):
    return int(frame.index.max()) == 2055


def save(rows, name):
    frame = pd.DataFrame(rows)
    frame.to_csv(out / name, index=False, lineterminator="\n", float_format="%.6f")
    return frame


# ---- i033 ------------------------------------------------------------------
annual, data = [], {}
for v in ["V1", "V2", "V2U", "V2R", "V3", "V6", "CAL", "V6C", "CALC"]:
    for c in CASES:
        p = path(v, c)
        if p is None:
            continue
        data[v, c] = load(p)
        annual.append(data[v, c].reset_index().assign(variant=v, case=c))
frame = pd.concat(annual, ignore_index=True)
frame[["variant", "case", "year"] + [x for x in frame.columns if x not in ("variant", "case", "year")]].to_csv(
    out / "i033_Expenditure_Annual.csv", index=False, lineterminator="\n", float_format="%.6f")
COLS = ["real_gdp"] + PARTS + ["depreciation"]
cum = []
PAIRS = [("capital_alone", "V2", "V1"), ("uniform_rate_on_capital", "V2U", "V2"), ("rent_unlinked_on_capital", "V2R", "V2"),
         ("firm_added", "V3", "V2"), ("M25e_candidate_vs_solver_only", "V6", "V1"), ("M25f_calibration", "CAL", "V6"),
         ("M25f_calibration_calm", "CALC", "V6C")]
for label, a, b in PAIRS:
    for c in CASES:
        if (a, c) not in data or (b, c) not in data:
            continue
        x, y = data[a, c], data[b, c]
        ok = complete(x) and complete(y)
        row = dict(comparison=label, a=a, b=b, case=c, status="OK" if ok else "STOP")
        if ok:
            row.update((k, float(v)) for k, v in (x - y)[COLS].sum().items())
            row.update(demand_bound_years_a=int(x.demand_bound.sum()), demand_bound_years_b=int(y.demand_bound.sum()))
        cum.append(row)
save(cum, "i033_Cumulative.csv")
gap = []
for v in ["V1", "V2", "V2U", "V2R", "V3", "V6", "CAL", "V6C", "CALC"]:
    for g in ("ZERO", "M05"):
        a, b = data.get((v, g + "_N3")), data.get((v, g + "_SQ"))
        if a is None or b is None or not (complete(a) and complete(b)):
            continue
        row = dict(variant=v, growth=g, **{k: float(x) for k, x in (a - b)[COLS].sum().items()})
        row.update(demand_bound_years_N3=int(a.demand_bound.sum()), demand_bound_years_SQ=int(b.demand_bound.sum()))
        gap.append(row)
save(gap, "i033_N3_minus_SQ.csv")

# ---- i034 ------------------------------------------------------------------
COMBOS = {"formal": ("O", "OC", False)}
for bits in ["000", "100", "010", "001", "110", "101", "011"]:
    COMBOS[bits] = ("F" + bits, "F%sC" % bits, bits[2] == "1")
COMBOS["111"] = ("V6", "V6C", True)
COMBOS["CAL"] = ("CAL", "CALC", True)
annual, cum = [], []
for label, (a, b, firm_on) in COMBOS.items():
    for c in CASES:
        pa, pb = path(a, c), path(b, c)
        if pa is None or pb is None:
            continue
        x, y = firm(pa, firm_on), firm(pb, firm_on)
        annual.append(x.reset_index().assign(combo=label, case=c, condition="complex"))
        annual.append(y.reset_index().assign(combo=label, case=c, condition="calm"))
        ok = complete(x) and complete(y)
        row = dict(combo=label, case=c, status="OK" if ok else "STOP")
        if ok:
            d = x - y
            for name in ("investment", "ordinary_investment", "recon_delivered", "recon_order", "wanted",
                         "ordinary_wanted", "renewal", "adjustment", "undelivered", "expansion_wanted",
                         "damage", "repair", "dwelling_damage"):
                row[name] = float(d[name].sum())
            row["nominal_investment"] = float((x.quote * x.investment - y.quote * y.investment).sum())
            row["nominal_quantity_part"] = float((y.quote * d.investment).sum())
            row["nominal_price_part"] = float((d.quote * x.investment).sum())
            row["dwelling_share_of_damage"] = float(x.dwelling_damage.sum() / x.damage.sum()) if x.damage.sum() else 0.0
        cum.append(row)
frame = pd.concat(annual, ignore_index=True)
frame[["combo", "case", "condition", "year"] + [x for x in frame.columns if x not in ("combo", "case", "condition", "year")]
      ].to_csv(out / "i034_Firm_Investment_Annual.csv", index=False, lineterminator="\n", float_format="%.6f")
table = save(cum, "i034_Complex_minus_Calm.csv")

# Shapley contribution of NORMAL, DAMAGE, FIRM to the complex-minus-calm gap (all 8 combinations needed)
NAMES = ["NORMAL", "DAMAGE", "FIRM"]
values = table[table.status == "OK"].set_index(["combo", "case"])
shap = []
for c in REP:
    keys = ["".join(str(b) for b in (i, j, k)) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    if any((k, c) not in values.index for k in keys):
        shap.append(dict(case=c, switch="(incomplete)"))
        continue
    for measure in ("investment", "ordinary_investment", "recon_delivered", "renewal", "adjustment", "undelivered"):
        total = {n: 0.0 for n in NAMES}
        for order in permutations(range(3)):
            bits = [0, 0, 0]
            for i in order:
                before = values.loc[("".join(map(str, bits)), c), measure]
                bits[i] = 1
                total[NAMES[i]] += values.loc[("".join(map(str, bits)), c), measure] - before
        for n in NAMES:
            shap.append(dict(case=c, measure=measure, switch=n, contribution=total[n] / 6,
                             all_off=values.loc[("000", c), measure], all_on=values.loc[("111", c), measure]))
save(shap, "i034_Shapley.csv")
print("i033 pairs", len(PAIRS), "i034 rows", len(cum), "shapley rows", len(shap))
