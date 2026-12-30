"""Byte identity (git blob SHA-1) of preserved Work originals against our runs; numeric gap otherwise.  Run inside a clone that has the Work commit."""
import subprocess,io,hashlib
from pathlib import Path
import pandas as pd
H=Path('/home/claude/h5'); C='cad1b3c118d53880d19b71ac28a2d3cad056dd94'
base='handoff/chatgpt-v1-real-financial-growth-integration-20261230/Raw/'
runs={f'JOIN_{p}':f'rt_join/runs/X_MC_JOIN_{p}' for p in ('SQ','F','N3')}|{f'RC50_{p}':f'rt_rc/runs/X_RC50_{p}' for p in ('SQ','F','N3')}
def git(*a): return subprocess.run(['/usr/bin/git',*a],capture_output=True,check=True).stdout
def gap(a,b):
    if list(a.columns)!=list(b.columns): return 'columns'
    if len(a)!=len(b): return f'rows {len(a)} vs {len(b)}'
    w=0.
    for c in a:
        if pd.api.types.is_numeric_dtype(a[c]) and pd.api.types.is_numeric_dtype(b[c]):
            x=(a[c].astype(float)-b[c].astype(float)).abs()/b[c].astype(float).abs().clip(lower=1)
            if x.notna().any(): w=max(w,float(x.max()))
        elif not a[c].astype(str).equals(b[c].astype(str)): return f'text:{c}'
    return w
rows=[]
for line in git('ls-tree','-r',C,base).decode().splitlines():
    sha,p=line.split()[2],line.split('\t',1)[1]; case,name=p[len(base):].split('/')[0],p.split('/')[-1]
    if case not in runs or not name.endswith('.csv'): continue
    f=H/runs[case]/name
    if not f.exists(): rows.append((case,name,False,'missing in ours')); continue
    mine=f.read_bytes(); same=hashlib.sha1(b'blob %d\0'%len(mine)+mine).hexdigest()==sha
    rows.append((case,name,same,'' if same else gap(pd.read_csv(io.BytesIO(git('cat-file','blob',sha))),pd.read_csv(io.BytesIO(mine)))))
pd.DataFrame(rows,columns=['case','file','byte_identical','max_relative_gap']).to_csv(H/'d/data/Independent_vs_Work_Originals.csv',index=False)
