"""Retain accepted raw files, execution logs and all raw byte digests."""
import csv
import hashlib
from pathlib import Path
import re
import shutil
import pandas as pd

out=Path("d-stage-b")
root=Path("d-calc")
status={tag:int(rc) for tag,rc in re.findall(r"(?m)^([A-Z0-9_]+) exit=(\d+) ",(out/"Execution.log").read_text())}
selected={"ROW_Funding.csv","Volume_Measure_Annual.csv","Native_Government_Cash.csv","Corporate_Funding_Plan.csv","Credit_Annual.csv","ROW_Export_Conversions.csv","F_Rebate_Annual.csv","External_Finance_Annual.csv"}
cases=[]
hashes=[]
for tag,rc in sorted(status.items()):
    path=root/"runs"/("X_"+tag)
    dest=out/"D_Raw"/tag
    dest.mkdir(parents=True,exist_ok=True)
    for file in sorted(path.glob("*.csv")):
        digest=hashlib.sha256(file.read_bytes()).hexdigest()
        keep=file.name in selected
        if keep:
            shutil.copyfile(file,dest/file.name)
        hashes.append((tag,file.name,file.stat().st_size,digest,"GITHUB" if keep else "WORKSPACE_ONLY"))
    shutil.copyfile(root/"logs"/("driver_"+tag+".log"),dest/"Driver.log")
    log=next(path.glob("job/staged/*/Execution.log"),None)
    if log:
        shutil.copyfile(log,dest/"Solver.log")
    full=path/"Kernel_ON_Annual.csv"
    last=int(pd.read_csv(full).year.max()) if full.is_file() else None
    it=path/"Iterations.csv"
    year_max=legacy=None
    if it.is_file():
        t=pd.read_csv(it,low_memory=False)
        phase=t.phase.notna() if "phase" in t else pd.Series(False,index=t.index)
        scores=t.loc[~phase].groupby("year").iteration.max().add(t.loc[phase].groupby("year").size(),fill_value=0)
        year_max=int(scores.max())
        legacy=int(t.iteration.max())
    cases.append((tag,rc,last,"COMPLETE" if rc==0 and last==2055 else "STOP",year_max,legacy,
                  "UNVERIFIED" if year_max is None else "PASS" if year_max<=1800 else "FAIL"))
for name,columns,rows in [
    ("D_Case_Ledger.csv",["case","exit","last_year","status","C13Y","legacy_C13","C13Y_result"],cases),
    ("D_Raw_Hashes.csv",["case","file","bytes","sha256","custody_scope"],hashes),
]:
    with (out/name).open("w",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(columns)
        writer.writerows(rows)
