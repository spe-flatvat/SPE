"""Use the fixed common medical claims kernel for the SQ fiscal medical index."""
import json
from pathlib import Path
import sys


def initialize(root, demography, cells, anchor):
    folder=Path(root)/"tree/handoff/f-common-endoflife-finalization-20261121"
    sys.path.insert(0,str(folder))
    from FMedical import Medical
    config=json.loads((folder/"Inputs.json").read_bytes())
    settings=dict(id="SQ_COMMON_ON",common=True,copay=False,provider=False)
    import Extend
    years=range(2026,Extend.END+1)
    population=demography["population"].tolist()
    model=Medical(config,settings,[anchor for _ in years],population)
    model.trajectory=demography[["population","japanese","foreign","under15","working_age","elderly"]].to_dict("records")
    model.c=Extend.medical_reference(model.c,model.trajectory)
    older={}
    for group,start,end in (("65_69",65,70),("70_74",70,75),("75plus",75,200)):
        subset=cells[cells.age_lower.ge(start)&cells.age_lower.lt(end)]
        for sex in ("female","male"):
            older[f"{group}_{sex}_population"]=subset.loc[subset.sex==sex].groupby("year").persons.sum()
    model.elder=[{k:float(v.loc[y]) for k,v in older.items()} for y in years]
    return model
