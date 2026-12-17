"""Copy completed diagnosis outputs and emit bounded B11-4 candidates."""
import csv
import json
from pathlib import Path
import shutil
import sys

from Analyze import read, write
from Run import IMPROVED, OFF, NH

work, analysis, out = (Path(p) for p in sys.argv[1:4])
settings=json.loads((work/"Cases.json").read_text())
shutil.copyfile(work/"Cases.json",out/"Cases.json")
for item in analysis.iterdir():
    if item.is_dir():
        shutil.copytree(item,out/item.name,dirs_exist_ok=True)
    else:
        shutil.copyfile(item,out/item.name)
logs=out/"Logs"
logs.mkdir(exist_ok=True)
for folder in sorted((work/"staged").iterdir()):
    shutil.copyfile(folder/"Execution.log",logs/(folder.name+".log"))

rows=read(analysis/"Series_Comparison.csv")
fields=("case","condition","path","risk_case","policy","mean_formation_gdp","mean_depreciation_gdp",
        "mean_formation_cfc","capital_retention_2055","supply_years","cumulative_transfer",
        "real_gdp_trn_2055","delta_b112_real_gdp_trn_2055","delta_b112_consumption_real_trn_2055",
        "delta_b112_gg_pb_2055","delta_b112_central_uncovered_need_2055","backlog_real_trn_2055")
measures=[{k:r[k] if k in fields[:5] else float(r[k]) for k in fields} for r in rows]
write(out/"B11-4_Candidates.csv",measures)
data={
    "status":"limited_diagnostics_only",
    "fixed_uniform_reference_case":NH,
    "fixed_uniform_same_initial_wanted_case":"nonhousing_2020_2024_envelope100",
    "cases":settings,
    "mechanism":{"effective_K":False,"reallocation":IMPROVED,"uniform":OFF,
                 "donor":"positive identifiable domestic consumption increment, limited by uniform fulfillment",
                 "recipient":"already authorized undelivered identifiable ordinary orders up to unmet wear",
                 "new_credit":False,"supplemental_issuance":False},
    "remaining":["asset-level productive services and replacement dependence","identified external and internal finance",
                 "validated sectoral consumption donor, VAT composition and demand substitution",
                 "fully separated demand and investment accounts","broader routes only by Owner authorization"],
    "outcomes":measures,
}
(out/"B11-4_Candidates.json").write_text(json.dumps(data,indent=2)+"\n")
