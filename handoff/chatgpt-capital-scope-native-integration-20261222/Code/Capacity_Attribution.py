"""Exact log-capacity contributions and the separate realised GDP margin."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

out=Path(sys.argv[1])
data=pd.read_csv(out/"Native_Annual.csv",float_precision="round_trip",low_memory=False)
rows=[]
for mode, book in data.groupby("capital_scope"):
    q=book[book.series.eq(f"CAP_{mode}_SQ_ANCHOR")].set_index("year").loc[2027:]
    def components(a):
        return pd.DataFrame(dict(technology=np.log(a.b10_technology),disruption=np.log(a.b10_disruption),
            capital=.35*np.log((a.capital_open-a.b10_damage)/a.capital_scope_opening_reference),
            labor=.65*np.log(a.b10_labor_index), demand_utilisation=np.log(a.real_gdp/a.capacity)))
    for series, policy in book.groupby("series"):
        a=policy.set_index("year").loc[2027:]
        diff=components(a)-components(q)
        log_capacity=np.log(a.capacity/q.capacity)
        log_gdp=np.log(a.real_gdp/q.real_gdp)
        diff["log_capacity"]=log_capacity
        diff["log_GDP"]=log_gdp
        diff["residual"]=log_gdp-diff[["technology","disruption","capital","labor","demand_utilisation"]].sum(axis=1)
        assert diff.residual.abs().max()<=1e-12
        rows.append(diff.reset_index().assign(series=series,comparator=f"CAP_{mode}_SQ_ANCHOR"))
result=pd.concat(rows,ignore_index=True)
result.to_csv(out/"Capacity_Attribution.csv",index=False)
print("log GDP attribution max residual",result.residual.abs().max())
