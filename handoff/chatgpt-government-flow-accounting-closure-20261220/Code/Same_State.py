"""Evaluate the former government cash-allocation formula at accepted new states."""
import sys
from pathlib import Path

import pandas as pd

behavior, statistics, run, output = map(Path, sys.argv[1:])
sys.path.insert(0,str(behavior / "Code"))
from income_model import build_params
from observed_loader import Obs

p = build_params(Obs(str(statistics)))
a = pd.read_csv(run/"Kernel_ON_Annual.csv").set_index("year")
g = pd.read_csv(run/"Government_Upstream.csv").set_index("year")
n = a.loc[g.index,"gdp_nominal"]
ss_nonmarket = a.loc[g.index,"ss_inkind_nonmarket"]
g["former_capital_same_state"] = p["GG_GFCF"]/p["gdp_gdp"]*n
rest = g.external_budget-g.former_capital_same_state-g.subsidies
former_nonmarket = (p["gdp_G"]-p["GG_CFC"]-p["HH_inkind_mk"])/p["gdp_gdp"]*n
former_nonmarket = former_nonmarket.clip(lower=0).combine(rest+ss_nonmarket,min)
g["former_gov_operations_same_state"] = former_nonmarket-ss_nonmarket.combine(former_nonmarket,min)
g["former_unknown_same_state"] = rest-g.former_gov_operations_same_state
g["identified_operations_change"] = g.producer_operations-g.former_gov_operations_same_state
g["identified_capital_change"] = g.gross_capital-g.former_capital_same_state
g["bridge_difference"] = (g.former_unknown_same_state-g.unknown
                          -g.identified_operations_change-g.identified_capital_change)
assert g.bridge_difference.abs().max()<1e-8
g.to_csv(output)
print(g[["former_unknown_same_state","unknown","identified_operations_change","identified_capital_change"]].sum().to_string())
