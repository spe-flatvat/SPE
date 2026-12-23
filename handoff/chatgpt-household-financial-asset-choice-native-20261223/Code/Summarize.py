"""Compare the last committed horizons and the last common year."""
import sys
from pathlib import Path

import pandas as pd

LABELS = dict(HH_SQ="SQ", HH_F="F", HH_N3="N3共通個人税", HH_BOTH="N3置換100%",
              HH_RSQ="SQ", HH_RF="F", HH_RN3="N3共通個人税", HH_RBOTH="N3置換100%")
CASH = {"HH_RSQ", "HH_RF", "HH_RN3", "HH_RBOTH"}


def main():
    results, fixed = map(Path, sys.argv[1:])
    annual = pd.read_csv(results/"Annual.csv")
    deltas = pd.read_csv(results/"Annual_Differences.csv")
    baseline = pd.read_csv(fixed/"Execution.csv").set_index("case")
    rows = []
    for outcome in pd.read_csv(results/"Execution.csv").itertuples():
        tag = outcome.case
        a = annual[annual.case == tag]
        if a.empty:
            continue
        common = deltas[deltas.case == tag].iloc[-1]
        final = a.iloc[-1]
        rows.append(dict(case=tag, policy=LABELS[tag], row="CASH_15" if tag in CASH else "NONE",
                         fixed_last_year=int(baseline.at[outcome.reference, "last"]),
                         years=len(a), final_year=int(final.year),
                         real_gdp=float(final.real_gdp), common_year=int(common.year),
                         real_gdp_delta_same_year=float(common.real_gdp),
                         primary_balance=float(final.gg_pb), government_debt=float(final.gg_debt),
                         household_deposit=float(final.deposit_close),
                         household_bond_annual=float(final.bond_executed),
                         household_bond_cumulative=float(a.bond_executed.sum()),
                         portfolio_foreign_demand_cumulative=float(a.foreign_demand.sum()),
                         new_foreign_execution=float(a.foreign_executed.sum()),
                         household_arrears=float(final.AP_HH), row_payables=float(final.AP_ROW),
                         all_payables=float(final.all_payables_close), status=outcome.status))
    summary = pd.DataFrame(rows)
    summary.to_csv(results/"Comparison.csv", index=False)
    with (results/"Comparison.md").open("w", encoding="utf-8") as out:
        out.write("# 政策比較\n\n")
        out.write("金額は兆円。GDPは実質、他は名目。GDP差は最終共通確定年におけるONと固定Workとの差。国債購入は最終確定年までの累計。\n\n")
        out.write("| 政策 | ROW債条件 | 最終確定年 | 実質GDP | 共通年 | GDP差 | 政府基礎的収支 | 家計預金 | 国債購入累計 |\n")
        out.write("| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |\n")
        for r in summary.itertuples():
            condition = "現金15" if r.row == "CASH_15" else "なし"
            out.write(f"| {r.policy} | {condition} | {r.final_year} | {r.real_gdp:.4f} | {r.common_year} | "
                      f"{r.real_gdp_delta_same_year:+.4f} | {r.primary_balance:.4f} | {r.household_deposit:.4f} | "
                      f"{r.household_bond_cumulative:.4f} |\n")


if __name__ == "__main__":
    main()
