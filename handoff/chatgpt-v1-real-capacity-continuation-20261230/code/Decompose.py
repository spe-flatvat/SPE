"""Attribute exact model capacity changes without rerunning archived cases."""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd

parser = argparse.ArgumentParser(description=__doc__)
for name in ("previous", "current", "demography", "output"):
    parser.add_argument(name, type=Path)
parser.add_argument("--timing", type=Path)
args = parser.parse_args()
demo = pd.read_csv(args.demography).set_index("year")
for year in range(2056, 2076):
    for col in ("under15", "working_age", "elderly"):
        demo.loc[year, col] = demo.loc[2055, col] * (demo.loc[2055, col] / demo.loc[2045, col]) ** ((year-2055)/10)
    demo.loc[year, "population"] = demo.loc[year, ["under15", "working_age", "elderly"]].sum()

def decompose(path):
    model = pd.read_csv(path/"Kernel_ON_Annual.csv", low_memory=False).set_index("year")
    risk = pd.read_csv(path/"Risk_Events.csv").set_index("year").reindex(model.index)
    annual = pd.DataFrame(index=model.index)
    annual["capacity"] = model.capacity
    annual["used_labor"] = model.labor
    annual["effective_labor"] = model.b10_labor.fillna(model.labor)
    annual["working_age"] = demo.working_age
    annual["population"] = demo.population
    annual["hours_identified"] = False
    annual["technology"] = .995 ** (annual.index-2026)
    annual["disruption"] = risk.applied_multiplier.fillna(1.)
    annual["capital_open"] = model.capital_open
    annual["damage"] = risk.applied_damage_real.fillna(0.)
    annual["repair"] = risk.applied_repair_real.fillna(0.)
    annual["formation"] = model.formation_real.fillna(0.)
    annual["depreciation"] = model.depreciation_real.fillna(0.)
    annual["capital_close"] = model.capital_close
    annual["capital_roll_gap"] = annual.capital_close-annual.capital_open-annual.formation+annual.depreciation+annual.damage-annual.repair
    annual["utilization"] = model.real_volume.div(model.capacity)
    annual["desired_to_capacity"] = model.desired_volume.div(model.capacity)
    annual["firm_formation"] = model.capital_firm_real
    k = annual.capital_open-annual.damage
    anchors = {
        "population": (annual.population, .65),
        "working_age_share": (annual.working_age/annual.population, .65),
        "workers_to_working_age": (annual.used_labor/annual.working_age, .65),
        "endogenous_skill": (annual.effective_labor/annual.used_labor, .65),
        "technology": (annual.technology, 1.),
        "disruption": (annual.disruption, 1.),
        "opening_capital": (annual.capital_open, .35),
        "current_damage": (k/annual.capital_open, .35),
    }
    reconstructed = np.full(len(annual), annual.capacity.iloc[0])
    for factors, power in anchors.values():
        reconstructed *= (factors/factors.iloc[0])**power
    annual["capacity_reconstruction_gap"] = annual.capacity-reconstructed
    periods = [("base", lambda x: x.iloc[0]), ("yoy", lambda x: x.shift())]
    if 2055 in annual.index:
        periods.append(("late", lambda x: x.loc[2055]))
    for term, prev in periods:
        log_delta = np.log(annual.capacity/prev(annual.capacity))
        mean = (annual.capacity-prev(annual.capacity))/log_delta.where(log_delta.ne(0))
        mean = mean.where(log_delta.ne(0), annual.capacity)
        for name,(factors,power) in anchors.items():
            annual[f"{term}_{name}"] = mean*power*np.log(factors/prev(factors))
        annual[f"{term}_residual"] = annual.capacity-prev(annual.capacity)-annual[
            [f"{term}_{name}" for name in anchors]].sum(axis=1)
    if 2055 in annual.index:
        annual.loc[:2054, [c for c in annual if c.startswith("late_")]] = np.nan
    annual["formation_through_prior"] = annual.formation.cumsum().shift(fill_value=0.)
    annual["depreciation_through_prior"] = annual.depreciation.cumsum().shift(fill_value=0.)
    annual["damage_through_prior"] = annual.damage.cumsum().shift(fill_value=0.)
    annual["repair_through_prior"] = annual.repair.cumsum().shift(fill_value=0.)
    return annual

runs = {}
for policy in ("SQ", "F", "N3"):
    for name, root, tag in [
        ("JOIN",args.previous,"X_MC_JOIN_"), ("LIQ",args.previous,"X_MC_LIQ_"),
        ("JOIN30",args.previous,"X_MC_JOIN30_"), ("RC50",args.current,"X_RC50_"),
        ("RC30",args.current,"X_RC30_"),
    ]:
        path=root/(tag+policy)
        if (path/"Kernel_ON_Annual.csv").is_file():
            runs[name+"_"+policy]=decompose(path)
if args.timing:
    path=args.timing/"X_RCTIMING_N3"
    if (path/"Kernel_ON_Annual.csv").is_file():
        runs["RCTIMING_N3"]=decompose(path)
out=pd.concat(runs,names=["case","year"]).reset_index()
out.to_csv(args.output/"Capacity_Decomposition.csv", index=False, float_format="%.12g")
capacity_errors=out.groupby("case")[["capacity_reconstruction_gap","capital_roll_gap","base_residual","yoy_residual","late_residual"]].agg(lambda s:s.abs().max())
capacity_errors.to_csv(args.output/"Capacity_Checks.csv",float_format="%.12g")
print(capacity_errors.to_string())
