"""Export the 12 fixed-condition comparisons used by the standalone UI."""
import csv
import json
from pathlib import Path
import math
import sys

root=Path(sys.argv[1])
out=Path(sys.argv[2])
def read(name,prefix):
    s=(root/name).read_text()
    return json.loads(s.removeprefix(prefix).strip().removesuffix(';'))
formal=read('formal.js','const FORMAL = ')
candidate=read('candidate.js','const CANDIDATE = ')
def index(source):
    return {(r['risk'],r['growth'],r['policy'],r['year']):r for r in source['rows']}
sets=[index(formal),index(candidate)]
fields=['real_gdp','household_income_real','government_debt']
def get(rows,r,g,p,y,k):
    return rows.get((r,g,p,y),{}).get(k)
def difference(a,b):
    return a-b if a is not None and b is not None else None
def summary(rows,r,g,p):
    values={k:get(rows,r,g,p,2055,k) for k in fields}
    for k in fields[:2]:
        differences=[difference(get(rows,r,g,p,y,k),get(rows,r,g,'SQ',y,k)) for y in range(2027,2056)]
        values[k+'_cumulative_minus_sq']=math.fsum(differences) if None not in differences else None
    return values
results=[]
for risk in ('NONE_PZ','COMPOUND'):
    for growth in (0,-0.005):
        for policy in ('SQ','F','N3'):
            f,c=[summary(rows,risk,growth,policy) for rows in sets]
            results.append(dict(risk=risk,growth=growth,policy=policy,
                                **{'v70_'+k:v for k,v in f.items()},
                                **{'v75_'+k:v for k,v in c.items()},
                                **{'delta_'+k:difference(c[k],v) for k,v in f.items()}))
with out.open('w',newline='') as file:
    w=csv.DictWriter(file,fieldnames=list(results[0]),lineterminator='\n');w.writeheader();w.writerows(results)
