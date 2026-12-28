"""Recompute annual solver evaluation counts and terminal residual tests."""
import ast
import hashlib
import io
from pathlib import Path
import subprocess
import pandas as pd

out=Path("d-stage-b")
ref="6d2253af10a713874624885e3d1b739a45c0f130"
folder="handoff/claude-post-m24-d-series-symmetry-20261228"
manifest=pd.read_csv(Path("d-fixed")/folder/"Manifest.csv").set_index("path")
rows=[]
def read(tag, source, payload):
    digest=hashlib.sha256(payload).hexdigest()
    t=pd.read_csv(io.BytesIO(payload),low_memory=False)
    for y,g in t.groupby("year"):
        wedge=g.phase.notna() if "phase" in g else pd.Series(False,index=g.index)
        ordinary=int(g.loc[~wedge,"iteration"].max())
        last=g.iloc[-1]
        vec=max(map(abs,ast.literal_eval(last.residual_vector)))
        residual=abs(last.cash_fiscal_delta)
        price=abs(last.price_identity_residual)
        spend=abs(last.expenditure_residual)
        n=ordinary+int(wedge.sum())
        rows.append((source,tag,y,ordinary,int(wedge.sum()),n,int(g.iteration.max()),
                     residual,price,spend,vec,"PASS" if n<=1800 else "FAIL",
                     "PASS" if max(residual,spend,vec)<=1e-8 and price<=1e-12 else "FAIL",digest))
for tag in ("EC_GM_NA_P_F","EH_GM_CP_P_SQ","EH_GM_NA_P_F","EH_GM_TW_P_F"):
    rel=f"Raw/{tag}/Iterations.csv"
    data=subprocess.check_output(["git","-C","spe","show",f"{ref}:{folder}/{rel}"])
    fixed=manifest.loc[rel]
    assert (len(data),hashlib.sha256(data).hexdigest())==(fixed.bytes,fixed.sha256)
    read(tag,"Claude_fixed_reaggregated",data)
for file in sorted(Path("d-calc/runs").glob("X_*/Iterations.csv")):
    read(file.parent.name[2:],"Work_fixed_environment",file.read_bytes())
pd.DataFrame(rows,columns=["source","case","year","ordinary","wedge","C13Y","legacy_C13","cash_fiscal_abs","price_abs","expenditure_abs","vector_max","C13Y_result","terminal_residual_result","raw_sha256"]).to_csv(out/"D_Solver_Annual.csv",index=False)
