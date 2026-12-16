"""Exercise the two-year persistence rule without changing any native inputs."""
import json
import math
import os

from Growth import production_model


def run(mode,demand,labor):
    os.environ["SPE_B102_MODE"]=mode
    os.environ["SPE_RISK_OPTIONS"]=json.dumps(dict(
        capital=[dict(damage_tw_real_trn=0.,damage_na_real_trn=0.,repairs_real_trn=0.)]*len(demand),
        multipliers=[1.]*len(demand),b10_technology_growth=0.))
    model=production_model(100.)
    result=[]
    for i,desired in enumerate(demand):
        opening=model.open(2026+i,labor[i],580.)
        output=min(desired,opening["capacity"])
        trace=dict(native_core_deflator=1.,wage_bill=.6*output,employer_contribution=.06*output)
        model.close(opening,(0.,),desired,output,trace)
        result.append(trace)
    return result


demand=[580.,500.,465.,650.,660.,665.]
labor=[100.]*len(demand)
weak=run("ON",demand,labor)
weak_off=run("NO_WEAKNESS",demand,labor)
assert weak[2]["b10_prevailing_weakness"]==0.
assert weak[3]["b10_prevailing_weakness"]>0.
assert weak[3]["b10_skill_factor"]<1.
assert weak[3]["b102_replacement_shortfall"]>weak_off[3]["b102_replacement_shortfall"]
assert weak[4]["b10_prevailing_weakness"]==0.
assert weak[4]["b10_skill_factor"]==1.
assert weak[4]["b10_capital_open"]==weak[3]["b10_capital_close"]
assert weak[5]["b10_prevailing_expansion"]>0.
expansion_off=run("NO_EXPANSION",demand,labor)
assert expansion_off[5]["b10_prevailing_expansion"]==0.
assert weak[5]["b10_ordinary_authorized"]>expansion_off[5]["b10_ordinary_authorized"]
assert math.isclose(weak[5]["b10_funding_reserve"],0.,abs_tol=1e-8)

growing_slack=run("ON",[580.,585.,590.,595.],[100.,120.,130.,140.])
assert all(r["b102_utilization"]<1. for r in growing_slack[1:])
assert all(r["b102_current_weakness"]==0. for r in growing_slack)
print("PASS: one-year shock; persistent demand weakness; recovery; capacity-constrained expansion; growing supply with slack")
