"""Independently aggregate the compound candidate matrix and policy-name controls."""
import csv
import sys
from pathlib import Path

import pandas as pd

base, claude, runs, output = map(Path, sys.argv[1:5])
tags = [p.name for p in sorted(claude.glob("*GM_CP_P_*")) if not p.name.startswith("CTL")]
rows = []
for source, root, prefix, candidates in (
    ("B0_fixed", base, "", ["GM_CP_P_" + p for p in ("SQ", "F", "N3")]),
    ("Claude_fixed", claude, "", tags),
    ("Public_environment", runs, "X_", [p.name[2:] for p in sorted(runs.glob("X_*"))
                                       if (p / "Kernel_ON_Annual.csv").is_file()]),
):
    for case in candidates:
        path = root / (prefix + case)

        def read(name):
            return pd.read_csv(path / (name + ".csv"), low_memory=False).set_index("year")

        v = read("Volume_Measure_Annual")
        v = v[~v.index.duplicated()].sort_index()
        if v.index.max() != 2055:
            continue
        growth = v.real_gdp_constant_price.pct_change().loc[2040:] * 100
        g, k = read("Government_Market"), read("Kernel_ON_Annual")
        c, f = read("Credit_Annual"), read("ROW_Funding")
        e = read("External_Finance_Annual").groupby(level=0).closing_export_claim.sum()
        hh = read("HH_Asset_Annual")
        rows.append(dict(source=source, case=case, gdp_2055=v.real_gdp_constant_price.loc[2055],
                         gdp_cum=v.real_gdp_constant_price.loc[2027:].sum(),
                         min_growth_2040on=growth.min(),
                         household_volume_cum=v.market_volume_constant_price.loc[2027:].sum(),
                         household_accrual_cum=hh.accrual_consumption.loc[2027:].sum(),
                         govt_debt_2055=k.gg_debt.loc[2055],
                         govt_unpaid_2055=k.AP_GOV.loc[2055],
                         export_claim_2055=e.loc[2055],
                         bank_bond_purchase_cum=g.fin_actual.loc[2027:].sum(),
                         direct_underwriting_max=g.boj_underwriting.abs().max(),
                         bank_credit_cum=c.approved_total.loc[2027:].sum(),
                         bank_equity_min=c.equity_close.loc[2027:].min(),
                         cb_draw_cum=c.get("cb_draw", pd.Series(dtype=float)).sum(),
                         exporter_cash_cum=f.nfc_cash_credit.loc[2027:].sum(),
                         row_hh_gross_cum=f.hh_issue.loc[2027:].sum()))
pd.DataFrame(rows).to_csv(output / "Compound_Comparison.csv", index=False)

left, right = (claude / (tag + "_GM_CP_P_SQ") for tag in ("CTLS", "CTLF"))
ledger = []
for file in sorted(set(p.name for p in left.glob("*.csv")) | set(p.name for p in right.glob("*.csv"))):
    if not (left / file).exists() or not (right / file).exists():
        ledger.append(dict(file=file, comparison="missing"))
        continue
    a, b = (pd.read_csv(folder / file, low_memory=False) for folder in (left, right))
    numeric = a.select_dtypes("number").columns.intersection(b.select_dtypes("number").columns)
    data = dict(file=file, sq_rows=len(a), f_label_rows=len(b))
    if len(a) == len(b):
        data["comparison"] = "same_length_position_numeric"
        data["max_numeric_difference"] = (a[numeric] - b[numeric]).abs().max().max()
    elif "year" in a and "year" in b:
        data["comparison"] = "different_detail_shape_year_coverage_only"
        data["year_coverage_matches"] = set(a.year) == set(b.year)
    else:
        data["comparison"] = "different_detail_shape_unresolved"
    ledger.append(data)
pd.DataFrame(ledger).to_csv(output / "Label_Control.csv", index=False)
