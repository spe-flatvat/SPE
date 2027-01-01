from pathlib import Path

import pandas as pd

output = Path("delivery")
peer = Path("fixed/raw/DF_M05_F")
accepted = pd.read_csv(output / "DF_Partial_Annual.csv")
volume = pd.read_csv(peer / "Volume_Measure_Annual.csv")
iterations = pd.read_csv(peer / "Iterations.csv")
comparison = accepted[["year", "real_gdp", "nominal_gdp", "iterations_recorded"]].merge(
    volume[["year", "real_gdp_constant_price", "gdp_nominal"]],
    on="year",
    validate="one_to_one",
)
assert comparison.year.tolist() == list(range(2027, 2038))
comparison["real_difference"] = comparison.real_gdp - comparison.real_gdp_constant_price
comparison["nominal_difference"] = comparison.nominal_gdp - comparison.gdp_nominal
comparison["peer_last_iteration"] = comparison.year.map(iterations.groupby("year").iteration.max())
comparison.to_csv(output / "DF_M05_F_Prefix_Comparison.csv", index=False)
print(iterations.loc[iterations.year.eq(2038)].tail(1)[
    ["iteration", "branch", "hh_old_cash_residual", "household_cash_residual", "firm_cash_residual"]
].to_string(index=False))
