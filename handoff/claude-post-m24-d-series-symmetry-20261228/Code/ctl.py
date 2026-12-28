import pandas as pd, numpy as np, glob, os, sys
a,b=sys.argv[1],sys.argv[2]
rows=[]
for f in sorted(glob.glob(a+"/*.csv")):
    n=os.path.basename(f)
    if not os.path.exists(os.path.join(b,n)): rows.append((n,"missing","","")); continue
    x=pd.read_csv(f,keep_default_na=False,na_values=[""],low_memory=False); y=pd.read_csv(os.path.join(b,n),keep_default_na=False,na_values=[""],low_memory=False)
    if x.shape!=y.shape or list(x.columns)!=list(y.columns): rows.append((n,"shape",str(x.shape)+str(y.shape),"")); continue
    num=x.select_dtypes("number").columns
    skip=[c for c in x.columns if c.startswith(("medical_","care_")) and n=="Policy_Tax.csv"]
    d=(x[num]-y[num]).abs().drop(columns=[c for c in skip if c in num])
    if n in ("Iterations.csv","Debt_Solver_2041.csv","Equilibrium_Probe_2041.csv"): kind="solver"
    else: kind="result"
    other=[c for c in x.columns if c not in num and c!="policy" and not x[c].astype(str).equals(y[c].astype(str))]
    m=float(np.nanmax(d.values)) if d.size else 0.
    if m>0 or other: rows.append((n,kind,m,",".join(d.max().sort_values(ascending=False).index[:2]) if m>0 else ",".join(other[:3])))
r=pd.DataFrame(rows,columns=["file","kind","maxabs","where"])
print(r[r.kind!="solver"].sort_values("maxabs",ascending=False,key=lambda s:pd.to_numeric(s,errors="coerce")).head(25).to_string(index=False))
print("files differing",len(r))
r.to_csv(sys.argv[3],index=False) if len(sys.argv)>3 else None
