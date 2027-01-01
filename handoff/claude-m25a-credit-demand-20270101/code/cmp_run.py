# usage: cmp_run.py CASE RUN_DIR  -- compare a run directory with the official base files
import os,sys,hashlib
import numpy as np, pandas as pd
case,run=sys.argv[1:3]
base=f'/home/claude/h27/work/base/{case}'
same=diff=miss=0;num=[]
for root,_,files in os.walk(base):
    for f in files:
        p=os.path.join(root,f);q=os.path.join(run,os.path.relpath(p,base))
        if not os.path.exists(q): miss+=1;continue
        if open(p,'rb').read()==open(q,'rb').read(): same+=1
        else: diff+=1;num.append(os.path.relpath(p,base))
print(case,'same',same,'diff',diff,'missing',miss)
for f in ['Kernel_ON_Annual.csv','Credit_Annual.csv','Corporate_Funding_Plan.csv','Volume_Measure_Annual.csv']:
    a=pd.read_csv(os.path.join(base,f));b=pd.read_csv(os.path.join(run,f))
    x=a.select_dtypes('number');y=b[x.columns] if a.shape==b.shape else None
    if y is None: print(f,'shape',a.shape,b.shape);continue
    d=(x-y).abs().fillna(0);rel=d/np.maximum(1,x.abs())
    print(f,'max abs',float(d.max().max()),'max rel',float(rel.max().max()))
