"""Produce fixed-case comparisons and aggregate the accepted native accounts."""
from pathlib import Path
import sys

import pandas as pd

root, package = map(Path, sys.argv[1:])
results = package / "Results"
annual = pd.read_csv(results / "Annual.csv")
fixed = pd.read_csv(root / "hh/Results/Annual.csv")
claims = pd.read_csv(results / "Claims_By_Class.csv")
mapping = {
    "real_gdp": "real_gdp",
    "real_hh": "real_consumption",
    "real_firm": "real_firm_investment",
    "capacity": "capacity",
    "AP_GOV": "AP_GOV",
    "gg_debt": "gg_debt",
    "gg_pb": "gg_pb",
    "government_issue": "gov_settled",
    "bank_credit": "bank_credit_executed",
    "bank_equity": "bank_equity",
    "bank_reserves": "bank_reserves",
}
flows = {"real_gdp", "real_hh", "real_firm", "gg_pb", "government_issue", "bank_credit"}
contrasts = []
cash = []
for case, group in annual.groupby("case"):
    current = group.set_index("year")
    assert list(current.index) == list(range(2026, 2056))
    for baseline in ("H0", "HBOOK", "H2", "H3"):
        reference = fixed[fixed.case.eq(case[:2] + baseline)].set_index("year")
        assert list(reference.index) == list(current.index)
        for metric, source in mapping.items():
            for year in current.index:
                value, base = current.loc[year, metric], reference.loc[year, source]
                contrasts.append((case, baseline, year, metric, value, base, value - base))
    run = root / "loss-runs" / f"{case[:2]}E1{case[2:]}final" / "Cash_Annual.csv"
    cash.append(pd.read_csv(run).assign(case=case))

def write(frame, name):
    frame.to_csv(results / f"{name}.csv", index=False, float_format="%.15g")

comparison = pd.DataFrame(contrasts, columns=[
    "case", "fixed_case", "year", "metric", "new_value", "fixed_value", "difference",
])
write(comparison, "Fixed_H_Comparison_Annual")
window = comparison[comparison.year.between(2027, 2055) & comparison.metric.isin(flows)]
window = window.groupby(["case", "fixed_case", "metric"])["difference"].sum(min_count=29)
write(window.rename("difference_sum_2027_2055").reset_index(), "Fixed_H_Comparison_Cumulative")

cash_annual = pd.concat(cash, ignore_index=True)
write(cash_annual, "Sector_Cash_Annual")
cash_flows = [name for name in cash_annual if name.startswith(("cash_in_", "cash_out_"))]
write(cash_annual.groupby("case")[cash_flows].sum(min_count=1).reset_index(),
      "Sector_Cash_Cumulative")
grouping = ["case", "debtor", "holder", "category", "valuation_status"]
movements = ["accrued", "acquired", "transferred", "repaid", "extinguished", "realised_loss"]
cumulative = claims.groupby(grouping)[movements].sum(min_count=1).add_suffix("_cumulative")
terminal = claims[claims.year.eq(2055)].groupby(grouping)[
    ["close", "overdue", "recoverable", "provision", "book_net"]
].sum(min_count=1).add_suffix("_2055")
write(cumulative.join(terminal, how="outer").reset_index(), "Sector_Claims_Cumulative_and_2055")

restart_details = []
restart_tables = {
    "Kernel_ON_Annual": (),
    "Balance_Sheets": ("sector", "instrument"),
    "Claim_Roll": ("debtor", "holder", "item", "origin", "type"),
    "Credit_Annual": (),
    "ledger": ("payer", "payee", "item"),
    "repayments": ("payer", "payee", "item", "origin_year"),
    "Capacity_Choice": (),
    "Government_Market": (),
    "Cash_Annual": (),
}
runs = root / "loss-runs"
for year in (2041, 2042):
    for seed in (8, -8):
        alternate = runs / f"C1E1D2_y{year}_s{seed}final"
        for table, keys in restart_tables.items():
            first = pd.read_csv(runs / "C1E1D2final" / f"{table}.csv")
            second = pd.read_csv(alternate / f"{table}.csv")
            for phase, compared_year in (("previous_commit", year - 1), ("accepted", year)):
                left = first[first.year.eq(compared_year)].drop(columns="year")
                right = second[second.year.eq(compared_year)].drop(columns="year")
                if keys:
                    left = left.sort_values(list(keys), kind="stable").reset_index(drop=True)
                    right = right.sort_values(list(keys), kind="stable").reset_index(drop=True)
                else:
                    left, right = left.reset_index(drop=True), right.reset_index(drop=True)
                if not left.columns.equals(right.columns) or len(left) != len(right) or left.empty:
                    restart_details.append((year, seed, phase, table, "", len(left), len(right), None,
                                            "MISSING_OR_DIFFERENT_STRUCTURE"))
                    continue
                for column in left:
                    a, b = left[column], right[column]
                    if column in keys or not (pd.api.types.is_numeric_dtype(a) and
                                              pd.api.types.is_numeric_dtype(b)):
                        diff = int((a.fillna("").astype(str) != b.fillna("").astype(str)).sum())
                        status = "LABEL_DIFFERENCE" if diff else "EXACT"
                    elif not a.isna().equals(b.isna()):
                        diff, status = None, "MISSING_VALUE_DIFFERENCE"
                    else:
                        diff = (a - b).abs().max()
                        status = "DIFFERENCE_ABOVE_1E-8" if diff > 1e-8 else "WITHIN_1E-8"
                    restart_details.append((year, seed, phase, table, column, len(left), len(right),
                                            diff, status))
write(pd.DataFrame(restart_details, columns=[
    "restart_year", "seed", "phase", "table", "column", "reference_rows", "restart_rows",
    "max_abs_numeric_or_count_label_mismatches", "status",
]), "Restart_Field_Comparisons")
