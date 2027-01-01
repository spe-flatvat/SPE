"""Build the static COMPARE data from the fixed v7.0 and independent CSVs."""
import csv
import json
import math
from pathlib import Path
import sys

public, work, extra, updated, population_file, out = map(Path,sys.argv[1:])
source = json.loads(public.read_text().removeprefix('const SCENARIOS = ').strip().removesuffix(';'))
metrics = source['metrics']
mapping = {name:name for name in metrics}
mapping.update(credit_execution='executed_nfc',nfc_credit_arrears_close='arrears_nfc_close')
def rows(path):
    with path.open(newline='') as handle:
        return list(csv.DictReader(handle))
def case(tag):
    risk, growth, policy = tag.split('_')
    return ('NONE_PZ' if risk=='DFC' else 'COMPOUND', -0.005 if growth=='M05' else 0, policy)
def number(v):
    if not v:
        return None
    n=float(v)
    return n if math.isfinite(n) else None
v70=[row for row in source['rows'] if 2027<=row['year']<=2055]
v75={}
extras={(r["tag"],int(r["year"])):r for r in rows(extra)}
for row in rows(work):
    if row['model']!='DF' or row['status']!='complete':
        continue
    tag=row['tag'];year=int(row['year'])
    if 2027<=year<=2055:
        risk,growth,policy=case(tag)
        row={**extras.get((tag,year),{}),**row}
        v75[tag,year]=dict(year=year,risk=risk,growth=growth,policy=policy,
                          **{k:number(row.get(col)) for k,col in mapping.items()})
new_tags=set()
if updated.is_file():
    new_rows=rows(updated)
    for tag in {r['tag'] for r in new_rows}:
        selected=[r for r in new_rows if r['tag']==tag]
        assert tag in ('DF_M05_F','DF_M05_SQ') and sorted(int(r['year']) for r in selected)==list(range(2027,2056))
        new_tags.add(tag)
        for row in selected:
            year=int(row['year']);risk,growth,policy=case(tag)
            v75[tag,year]=dict(year=year,risk=risk,growth=growth,policy=policy,
                              **{k:number(row.get(col)) for k,col in mapping.items()})
population={int(row["year"]):float(row["population"]) for row in rows(population_file)}
for row in v70:
    if row["real_gdp_per_person_yen"] is not None:
        implied=row["real_gdp"]*1e12/population[row["year"]]
        assert abs(implied-row["real_gdp_per_person_yen"])<0.001
for row in v75.values():
    if row["real_gdp"] is not None:
        row["real_gdp_per_person_yen"]=row["real_gdp"]*1e12/population[row["year"]]
assert len(v70)==348 and len(v75)==29*(11+('DF_M05_F' in new_tags))
def dump(name,key,value):
    (out/name).write_text('const '+key+' = '+json.dumps(value,ensure_ascii=False,separators=(',',':'),allow_nan=False)+';\n')
dump('formal.js','FORMAL',{'rows':v70,'metrics':metrics})
dump('candidate.js','CANDIDATE',{'rows':list(v75.values()),'measured':sorted(new_tags)})
