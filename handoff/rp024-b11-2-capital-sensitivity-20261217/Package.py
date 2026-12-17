"""Package results, fixed-input receipts and B11-3 diagnostic candidates."""
import csv
import hashlib
import json
from pathlib import Path
import shutil
import sys

from Analyze import write, read
from Run import CONTROL, NH

case_ids = [
    (CONTROL, "reference", "fixed native reexecution"),
    ("initial_scope_only_nh", "normalization_diagnostic",
     "changes effective opening K while keeping legacy disaster exposure unchanged"),
    ("nonhousing_retention_normalized_K3", "isolated_loss_stress",
     "quantifies loss without simultaneously assuming funding capacity"),
    ("neutral_utilization_100", "bounded_diagnostic",
     "keeps the existing envelope; tests reserve utilization with no new funding source"),
    (NH, "conditional_scope_and_funding_stress",
     "near observed formation rates; test documented scope and funding before calibration"),
    ("nonhousing_2020_2024_envelope100", "paired_hypothesis",
     "same neutral wanted amount; separates envelope and expansion headroom"),
    ("linked_envelope_at_nh_scale", "structural_control",
     "keeps the 90-percent neutral replacement ratio at the new K and loss rate"),
    ("funding_only", "isolated_upper_stress",
     "tests response to expansion with baseline loss calibration"),
    ("all_2020_2024_envelope90", "different_asset_scope_stress",
     "national total including housing; effective productive scope unresolved"),
]


def package(work,cache,analysis,out):
    cases=json.loads((work/"Cases.json").read_text())
    shutil.copyfile(work/"Cases.json",out/"Cases.json")
    write(out/"Cases.csv",[dict(case_id=i,**case) for i,case in cases.items()])
    for file in analysis.iterdir():
        target=out/file.name
        if file.is_dir():
            shutil.copytree(file,target,dirs_exist_ok=True)
        else:
            shutil.copyfile(file,target)
    logs=out/"Logs"
    logs.mkdir(exist_ok=True)
    schedules={}
    for folder in sorted((work/"staged").iterdir()):
        shutil.copyfile(folder/"Execution.log",logs/(folder.name+".log"))
        path=work/"native"/folder.name/"Schedule.json"
        if path.exists():
            schedules[folder.name]=json.loads(path.read_text())
    (out/"Native_Schedules.json").write_text(json.dumps(schedules,indent=2)+"\n")
    receipts=[]
    for p in sorted(cache.rglob("*")):
        if p.is_file() and not p.name.endswith((".commit",".download")):
            pin,*parts=p.relative_to(cache).parts
            b=p.read_bytes()
            receipts.append(dict(commit=pin,path="/".join(parts),bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
    write(out/"Fixed_Source_Receipts.csv",receipts)
    metrics={}
    for r in read(analysis/"Series_Comparison.csv"):
        if (r["condition"],r["path"],r["risk_case"])!=("C","NEGATIVE_M05","BACKGROUND"):
            continue
        metrics.setdefault(r["case"],[]).append({k:(r[k] if k=="policy" else float(r[k]))
            for k in ("policy","real_gdp_trn_2055","capital_retention_2055","mean_formation_gdp",
                      "mean_depreciation_gdp","mean_formation_cfc","supply_years","cum_delta_gdp_b10",
                      "delta_b10_gg_pb_2055","delta_b10_central_uncovered_need_2055")})
    candidates=[dict(case_id=name,status=status,reason=reason,settings=cases[name],
                     metrics_C_NEGATIVE_M05_BACKGROUND=metrics.get(name,[]))
                for name,status,reason in case_ids]
    write(out/"B11-3_Candidates.csv",[
        dict(case_id=x["case_id"],status=x["status"],reason=x["reason"],**x["settings"],**y)
        for x in candidates for y in x["metrics_C_NEGATIVE_M05_BACKGROUND"]])
    (out/"B11-3_Candidates.json").write_text(json.dumps(dict(
        adoption="OWNER_DECISION_PENDING",
        observed_nonhousing=dict(formation_gdp=.23185975204705872,depreciation_gdp=.22114689402942458,
                                  formation_cfc_ratio_of_average_shares=1.0484422721135245),
        unidentified=["funding sources","ex ante wanted orders","delivery capacity and timing",
                      "capital services and productive asset scope","replacement and reconstruction overlap"],
        next_comparison=["track asset-specific depreciation and effective capital separately",
                         "compare alternative finance sources under resource and cash closure",
                         "separate B10's nominal price response from real quantities",
                         "keep the native control and compare recovery against same-case peacetime"],
        cases=candidates),indent=2)+"\n")


if __name__=="__main__":
    package(*(Path(x) for x in sys.argv[1:5]))
