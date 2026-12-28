"""Keep case logs and generated CSVs, with explicit GitHub delivery selection."""
import csv, hashlib, os, re, shutil, sys
from pathlib import Path
run,out=map(Path,sys.argv[1:])
raw=out/"Raw"
all_raw=out.parent/"c-case-originals"
core={"Kernel_ON_Annual.csv","Volume_Measure_Annual.csv","Native_Government_Cash.csv","Credit_Annual.csv",
      "Dividend_Rule_Annual.csv","Corporate_Funding_Plan.csv","Sector_Book.csv","Credit_Choice.csv",
      "F_Rebate_Annual.csv","Government_Market.csv","Capacity_Choice.csv","enterprise_profit.csv"}
selected=set()
for log in (out/"Logs").glob("*.log"):
    selected |= set(re.findall(r"(?m)^([A-Z0-9_]+) exit=\d+ ",log.read_text()))
for tag in sorted(selected):
    p=run/"runs"/("X_"+tag)
    dst=raw/tag
    stash=all_raw/tag
    dst.mkdir(parents=True,exist_ok=True)
    stash.mkdir(parents=True,exist_ok=True)
    files={f.name:f for f in sorted(p.glob("*.csv"))}
    if not files:
        files={f.name:f for f in p.glob("job/staged/*/exec/*.csv")}
    for f in ("Iterations.csv",):
        if f not in files:
            t=next(p.rglob(f),None)
            if t:
                files[f]=t
    with (dst/"Raw_Hashes.csv").open("w",newline="") as o:
        w=csv.writer(o,lineterminator="\n")
        w.writerow(["file","bytes","sha256","delivered"])
        for name,f in sorted(files.items()):
            size=f.stat().st_size
            include=name in core and ("_P_F" in tag if name=="F_Rebate_Annual.csv" else True)
            include=include or (name=="Underwriting_Candidates.csv" and tag in {"C3P_GM_CP_P_SQ","C3P_GM_CP_P_F","C3R_GM_CP_P_SQ","C2_GM_CP_P_SQ"})
            if not (stash/name).exists():
                os.link(f,stash/name)
            if include and not (dst/name).exists():
                os.link(f,dst/name)
            with f.open("rb") as stream:
                sha=hashlib.file_digest(stream,"sha256").hexdigest()
            w.writerow([name,size,sha,"YES" if include else "WORKSPACE_ONLY"])
    log=next(p.glob("job/staged/*/Execution.log"),None)
    if log:
        shutil.copyfile(log,dst/"Solver.log")
    log=run/"logs"/("driver_"+tag+".log")
    if log.exists():
        shutil.copyfile(log,dst/"Driver.log")
print(len(selected),"case directories retained")
