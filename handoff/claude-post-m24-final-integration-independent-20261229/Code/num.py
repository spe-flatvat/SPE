import pandas as pd,numpy as np
from pathlib import Path
d=Path('r/handoff/chatgpt-post-m24-final-integration-20261229/Raw')
for run in sorted(Path('root/runs').glob('X_FINAL*')):
    f=run/'Kernel_ON_Annual.csv'
    if not f.exists(): continue
    a=pd.read_csv(f,low_memory=False); b=pd.read_csv(d/run.name[2:]/'Kernel_ON_Annual.csv',low_memory=False)
    same=list(a.columns)==list(b.columns) and len(a)==len(b)
    worst=[];nonnum=0
    for c in b.columns:
        x,y=a[c],b[c]
        if pd.api.types.is_numeric_dtype(x) and pd.api.types.is_numeric_dtype(y):
            if (x.isna()!=y.isna()).any(): nonnum+=1
            e=(x-y).abs().max(); 
            if e==e: worst.append((e,c))
        elif not x.fillna('').astype(str).equals(y.fillna('').astype(str)): nonnum+=1
    worst.sort(reverse=True)
    print(run.name[2:],'shape_same',same,'text/NA mismatches',nonnum,'max abs diff',[(c,float('%.2e'%e)) for e,c in worst[:3]])
