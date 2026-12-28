"""Rebuild fixed Claude solver counts from original iteration rows."""
import csv, hashlib, io, subprocess, sys
from pathlib import Path
import pandas as pd

fixed,out=map(Path,sys.argv[1:])
commit="75b0db52fbfcf05fb54066fda741d075300a54ab"
path="handoff/"+fixed.name
manifest={r["path"]:(int(r["bytes"]),r["sha256"]) for r in csv.DictReader((fixed/"Manifest.csv").open())}
runs=pd.read_csv(out/"Solver_Annual_Diagnostics.csv").set_index(["case","year"])
result=[]
target=("C3_GM_CP_P_F","C3_GM_NA_P_SQ","C1_GM_CP_P_F","C3P_GM_CP_P_F",
        "C3_G0_PZ_P_N3","C2_G0_PZ_P_N3","C1_G0_PZ_P_N3")
for tag in target:
    name=f"Raw/{tag}/Iterations.csv"
    raw=subprocess.check_output(["git","-C","spe","cat-file","blob",f"{commit}:{path}/{name}"])
    count,digest=manifest[name]
    assert (len(raw),hashlib.sha256(raw).hexdigest())==(count,digest)
    data=pd.read_csv(io.BytesIO(raw),low_memory=False)
    if "phase" not in data:
        data["phase"]=None
    for y,t in data.groupby("year"):
        normal=t[t.phase.isna()]
        phase=t[t.phase.notna()]
        n=int(normal.iteration.max())
        w=len(phase)
        old=int(t.iteration.max())
        cash=normal.iloc[-1].cash_fiscal_delta
        key=(tag,int(y))
        if key in runs.index:
            r=runs.loc[key]
            result.append((tag,int(y),n,w,n+w,old,cash,int(r.ordinary_evaluations),int(r.wedge_evaluations),
                           int(r.C13Y),int(r.legacy),r.terminal_cash_fiscal,int(r.C13Y)-(n+w),digest))
        else:
            result.append((tag,int(y),n,w,n+w,old,cash,None,None,None,None,None,None,digest))
cols=["case","year","fixed_ordinary","fixed_wedge","fixed_C13Y","fixed_legacy","fixed_terminal_cash_fiscal",
      "independent_ordinary","independent_wedge","independent_C13Y","independent_legacy","independent_terminal_cash_fiscal",
      "difference_C13Y","fixed_original_SHA256"]
pd.DataFrame(result,columns=cols).to_csv(out/"Fixed_Solver_Comparison.csv",index=False,float_format="%.12g")
