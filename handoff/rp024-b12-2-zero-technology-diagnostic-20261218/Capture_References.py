"""Extract only observed external-path fields from the native pre-solve staging trace."""
import csv
import json
from pathlib import Path
import sys

root,log=map(Path,sys.argv[1:])
common=json.loads((root/"common_n3.json").read_text())
f=json.loads((root/"f/F_Runtime_Trace.json").read_text())["years"]
f_annual=json.loads((root/"f.json").read_text())[0]
with log.open("w",newline="") as stream:
    writer=csv.writer(stream,lineterminator="\n")
    writer.writerow(("policy","year","nonlabor_factor","native_labor","labor_anchor","old_core","population"))
    for policy,records in (("SQ",common[0]),("N3",common[1]),("F",f)):
        for i,r in enumerate(records):
            pop=f_annual[i]["population"] if policy=="F" else r["macro_row"]["population_persons"]
            writer.writerow((policy,r["year"],r["nonlabor_factor"],r["labor"],r["labor_anchor"],r["coreY"],pop))
