"""Verify the fixed-prefix replay and summarize all solver phases."""
import ast
import sys
from pathlib import Path

import pandas as pd


run, prior, out = map(Path,sys.argv[1:])
control = pd.read_csv(prior).query('case == "C2"').set_index("year")
run_annual = pd.read_csv(run/"Kernel_ON_Annual.csv").set_index("year")
fields = ["gdp_nominal","real_gdp","capacity","formation_real","nominal_tax","gg_pb","gg_debt"]
joined = run_annual.loc[control.index,fields]
diff = joined-control[fields]
diff.to_csv(out/"Fixed_Prefix_Differences.csv")
trial = pd.read_csv(run/"Iterations.csv")
trial["full_residual_max_abs"] = trial.residual_vector.map(
    lambda seq: max(map(abs,ast.literal_eval(seq))))
trial["phase"] = trial["phase"].fillna("FIXED_POINT") if "phase" in trial else "FIXED_POINT"
rows = []
for (year,phase,branch),group in trial.groupby(["year","phase","branch"],sort=False):
    rows.append(dict(year=year,phase=phase,branch=branch,count=len(group),
                     lowest_core_residual=group.full_residual_max_abs.min(),
                     lowest_expenditure_residual=group.expenditure_residual.abs().min(),
                     last_core_residual=group.full_residual_max_abs.iloc[-1]))
pd.DataFrame(rows).to_csv(out/"Solve_Phases.csv",index=False)
print("Fixed comparison through",control.index.max(),"max annual error",diff.abs().max().max())
print("Rerun committed through",run_annual.index.max(),"trial rows",len(trial))
print("2052 counts",trial.loc[trial.year.eq(2052)].groupby(["phase","branch"]).size().to_dict())
