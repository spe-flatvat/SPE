"""Same-model diagnostic comparing the existing 2041 LOW_SEED switch."""
import sys
from pathlib import Path
import pandas as pd
root=Path(sys.argv[1])
a=pd.read_csv(root/"Candidate_Annual.csv").set_index(["case","year"])
g=pd.read_csv(root/"Solver_Annual_Diagnostics.csv").set_index(["case","year"])
ref,candidate="C3_G0_PZ_P_N3","DIAGSEED_G0_PZ_P_N3"
if candidate not in a.index.get_level_values("case"):
    raise SystemExit(0)
x=a.loc[candidate].select_dtypes("number")
y=a.loc[ref][x.columns]
z=pd.DataFrame({
    "seed_iteration_count":g.loc[candidate].C13Y,
    "control_iteration_count":g.loc[ref].C13Y,
    "nominal_gdp_delta":x.nominal_gdp-y.nominal_gdp,
    "real_gdp_delta":x.real_gdp-y.real_gdp,
    "cash_fiscal_end_seed":g.loc[candidate].terminal_cash_fiscal,
    "cash_fiscal_end_control":g.loc[ref].terminal_cash_fiscal,
    "max_annual_metric_delta":(x-y).abs().max(axis=1),
})
z.to_csv(root/"Seed_Diagnostic_Comparison.csv",float_format="%.12g")
