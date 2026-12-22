"""Policy differences conditional on each full path, with fixed comparable field units."""
from pathlib import Path
import sys
import pandas as pd

out=Path(sys.argv[1])
data=pd.read_csv(out/"Policy_Comparison.csv",float_precision="round_trip",low_memory=False)
base_fields=["real_gdp","gdp_nominal","I_firm","HH_disposable","cash_delivery_household_consumption",
             "hh_disposable_real_2026","hh_cash_consumption_real_2026","nominal_tax","gg_pb","gg_debt",
             "fiscal_uncovered_need","capital_close"]
known={
    "N3_100":["CAP_ON1_N3_BOTH_ANCHOR","DEBT_LOW_SEED_N3_BOTH","DEBT_LOW_DAMPING_N3_BOTH","EQ_BOTH_SEED09_FULL"],
    "N3":["CAP_ON1_N3_ANCHOR"],
    "SQ":["CAP_ON1_SQ_ANCHOR","EQ_SQ_SEED12_FULL"],
    "F":["CAP_ON1_F_ANCHOR","EQ_F_SEED12_FULL"],
}
index=data.set_index(["series","year"])
cases=set(data.series)
rows=[]
for a,b in (("N3_100","N3"),("N3_100","SQ"),("F","SQ")):
    for one in (x for x in known[a] if x in cases):
        for two in (x for x in known[b] if x in cases):
            diff=index.loc[one,base_fields]-index.loc[two,base_fields]
            rows.append(diff.reset_index().assign(series=one,comparator=two,
                        condition="SOLVER_BRANCH_CONDITIONAL"))
pd.concat(rows,ignore_index=True).to_csv(out/"Branch_Conditional_Differences.csv",index=False)
