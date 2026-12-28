"""Attribute excessive iteration counts to the actual outer search endpoints."""
import ast, hashlib, io, subprocess, sys
from pathlib import Path
import pandas as pd

fixed,runs,out=map(Path,sys.argv[1:])
commit="75b0db52fbfcf05fb54066fda741d075300a54ab"
base=f"handoff/{fixed.name}"
manifest=pd.read_csv(fixed/"Manifest.csv").set_index("path")
targets=("C3_GM_CP_P_F","C3_GM_NA_P_SQ","C1_GM_CP_P_F","C3P_GM_CP_P_F")
rows=[]
for tag in targets:
    filename=f"Raw/{tag}/Iterations.csv"
    raw=subprocess.check_output(["git","-C","spe","cat-file","blob",f"{commit}:{base}/{filename}"])
    assert len(raw)==manifest.at[filename,"bytes"]
    assert hashlib.sha256(raw).hexdigest()==manifest.at[filename,"sha256"]
    local=runs/("X_"+tag)/"Iterations.csv"
    sources=[("CLAUDE_FIXED",raw)]
    if local.is_file():
        sources.append(("INDEPENDENT_PUBLIC_ENV",local.read_bytes()))
    for origin,b in sources:
        values=pd.read_csv(io.BytesIO(b),low_memory=False).dropna(subset=["phase"])
        for y,yr in values.groupby("year"):
            if len(yr)<=1400:
                continue
            endpoints=yr[yr.phase.eq("ENDPOINT")]
            for x in endpoints.itertuples():
                rs=max(map(abs,ast.literal_eval(x.residual_vector)))
                rows.append((tag,origin,int(y),int(x.iteration),x.branch,x.wedge,x.wedge_residual,
                             rs,abs(x.wedge_residual)<=1e-8,rs<=1e-8))
columns=["case","origin","year","log_iteration","branch","wedge","wedge_residual","inner_max_residual",
         "outer_wedge_tolerance_met","inner_tolerance_met"]
pd.DataFrame(rows,columns=columns).to_csv(out/"Solver_Wedge_Endpoints.csv",index=False,float_format="%.12g")
