"""Inventory fixed 81 jobs and contrast common scenario/condition keys."""
import json
from pathlib import Path
import sys
import pandas as pd

fixed, out = map(Path, sys.argv[1:])
csv = pd.read_csv(out / "Case_Ledger.csv", keep_default_na=False)
metrics = json.loads((out / "Metrics.json").read_text())
a = pd.read_csv(fixed / "Data/Annual_Comparison.csv").join(
    pd.read_csv(fixed / "Ledger/Scheme_Ledger.csv").groupby(["run","year"]).benefits_due.sum().rename("social_benefits_due"),on=["run","year"])
series = {tag: x.set_index("year").sort_index() for tag,x in a.groupby("run")}
groups, contrasts = [], []
for (g,s,c), entries in csv.groupby(["growth","scenario","condition"]):
    fixed_ready = {r.policy:r.case for r in entries.itertuples() if r.case in series}
    candidate_ready = [r.policy for r in entries.itertuples() if r.status=="READY"]
    groups.append(dict(growth=g,scenario=s,condition=c,fixed_policies="|".join(sorted(fixed_ready)),
                       initial_env_policies="|".join(sorted(candidate_ready)),
                       fixed_complete_trio=len(fixed_ready)==3, initial_env_complete_trio=len(candidate_ready)==3))
    if "SQ" not in fixed_ready:
        continue
    ref = fixed_ready["SQ"]
    for p,tag in fixed_ready.items():
        if p=="SQ": continue
        for m,(_,_,kind) in metrics.items():
            A,B=series[tag][m],series[ref][m]
            values=[("2055", A.at[2055],B.at[2055])]
            if kind=="flow": values.append(("2027–2055",A.sum(),B.sum()))
            for period,v,b in values:
                contrasts.append(dict(case=tag,comparator=ref,metric=m,period=period,fixed_alt_value=v,
                                      fixed_alt_SQ=b,delta=v-b,relative=(v-b)/abs(b) if b else None))
pd.DataFrame(groups).to_csv(out/"Fixed_Group_Coverage.csv",index=False)
pd.DataFrame(contrasts).to_csv(out/"Fixed_Alternate_Differences.csv",index=False,float_format="%.12g")
