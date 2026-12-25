"""GDP expenditure composition by run.  gdp.py RUNS  (from the delivery root)."""
import sys
import pandas as pd
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import Y, rd, cases, is_run
R = sys.argv[1]; new, old, ALL = cases(); out = []
for c, v in ALL.items():
    if not is_run(v): continue
    k = rd(R, c, "Kernel_ON_Annual").set_index("year").reindex(Y)
    z = lambda n: k[n].fillna(0.0) if n in k else pd.Series(0.0, index=Y)
    out.append(pd.DataFrame(dict(case=c, policy=v["policy"], year=Y, gdp_nominal=k.gdp_nominal, deflator=k.defl, owner_service=k.owner_service, market_consumption_nominal=k.HH_market_consumption, npish_consumption_nominal=k.C_npish,
        HH_housing_inv=k.HH_housing_inv, I_firm=k.I_firm, I_gg=k.I_gg, I_npish=k.I_npish, X=k.X, M=k.M, government_consumption=k.G_cash + k.G_noncash_cfc, undelivered_adjustment=z("cash_delivery_unpaid_domestic_orders")), index=Y))
pd.concat(out).to_csv("Data/GDP_Composition_M24m.csv", index=False, float_format="%.10g")
