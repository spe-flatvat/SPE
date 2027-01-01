#!/usr/bin/env python3
"""Annual expenditure decomposition of constant-price real GDP.  usage: gdp_decomp.py RAW_DIR
real = domestic market consumption + imputed rent + firm, dwelling, government, NPISH investment
       + other (government consumption and net exports excluding consumption imports), constant prices."""
import pandas as pd
from pathlib import Path

PARTS = ["market_consumption", "imputed_rent", "firm_investment", "dwelling_investment",
         "government_investment", "npish_investment", "other"]


def load(run):
    run = Path(run)
    k = pd.read_csv(run / "Kernel_ON_Annual.csv").set_index("year")
    m = pd.read_csv(run / "Volume_Measure_Annual.csv").set_index("year")
    y = k.index[(k.index >= 2027) & (k.index <= 2055)]
    k, m = k.loc[y], m.loc[y]
    d = m.deflator
    out = pd.DataFrame(index=y)
    out["real_gdp"] = m.real_gdp_constant_price
    out["market_consumption"] = (1 - m.import_share) * m.market_volume_constant_price
    out["imputed_rent"] = k.owner_service / d
    for name, col in (("firm_investment", "capital_firm_real"), ("dwelling_investment", "capital_housing_real"),
                      ("government_investment", "capital_government_real"), ("npish_investment", "capital_npish_real")):
        out[name] = k[col] * k.capital_price / d
    out["other"] = out.real_gdp - out[PARTS[:-1]].sum(axis=1)
    out["capacity"] = k.capacity
    out["demand_bound"] = (k.real_volume < k.capacity - 1e-6).astype(int)
    out["depreciation"] = k.depreciation_real
    for a in "BNHG":
        out["depreciation_" + a] = k["m25e_%s_dep" % a] if "m25e_%s_dep" % a in k else float("nan")
        out["stock_open_" + a] = k["m25e_%s_open" % a] if "m25e_%s_open" % a in k else float("nan")
    out["spare_capacity"] = k.capacity - k.real_volume
    out["supply_unfilled_demand"] = (k.desired_volume - k.real_volume).clip(lower=0)
    out["firm_undelivered"] = k.F_undelivered / k.capital_price
    out["capacity_dwellings"] = k["b10_m25e_capacity_housing"] if "b10_m25e_capacity_housing" in k else float("nan")
    out["rent_share"] = k["m25e_rent_share"] if "m25e_rent_share" in k else float("nan")
    return out
