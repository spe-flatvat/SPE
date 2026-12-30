"""Period independence (30y vs first 30 years of 50y), patch neutrality and accepted residuals. -> out/Period_Check.csv, out/Residual_Check.csv"""
import json, glob
from pathlib import Path
import pandas as pd
H=Path('/home/claude/h5')
TABLES=('Kernel_ON_Annual','Volume_Measure_Annual','Credit_Annual','Government_Market','ROW_Funding','HH_Asset_Annual','Cash_Annual')
rows=[]
def cmp(label,a,b,last):
    for t in TABLES:
        x=pd.read_csv(H/a/(t+'.csv')); y=pd.read_csv(H/b/(t+'.csv'))
        x=x[x.year<=last].reset_index(drop=True); y=y[y.year<=last].reset_index(drop=True)
        same_cols=[c for c in x.columns if c in y.columns]
        rows.append(dict(check=label,table=t,rows=len(x),last_year=last,equal_values=bool(len(x)==len(y) and len(same_cols)==len(x.columns) and all(x[c].equals(y[c]) if x[c].dtype==y[c].dtype else x[c].astype(float).equals(y[c].astype(float)) for c in same_cols))))
cmp('30y_unswitched_review_stage_vs_Work_stage_50y_N3','rt_rev2/runs/X_OFF30_N3','rt_rc/runs/X_RC50_N3',2055)
cmp('20y_unswitched_review_stage_vs_Work_stage_50y_SQ','rt_rev/runs/X_R_CTL_SQ','rt_rc/runs/X_RC50_SQ',2045)
p=pd.DataFrame(rows); p.to_csv(H/'out/Period_Check.csv',index=False)
print(p.groupby('check').equal_values.agg(['sum','count']))
res=[]
for d in sorted(glob.glob(str(H/'rt_*/runs/X_*'))):
    d=Path(d); f=d/'Iterations.csv'
    if not f.exists(): res.append(dict(run=f'{d.parent.parent.name}/{d.name}',accepted=False)); continue
    it=pd.read_csv(f)
    if 'phase' in it: it=it[it.phase.isna()]
    t=it.groupby('year').tail(1)
    res.append(dict(run=f'{d.parent.parent.name}/{d.name}',accepted=True,first_year=int(t.year.min()),last_year=int(t.year.max()),
        accepted_residual_max=max(t.residual_vector.map(lambda x:max(map(abs,json.loads(x)))))))
r=pd.DataFrame(res); r.to_csv(H/'out/Residual_Check.csv',index=False,float_format='%.6g')
print(len(r), r.accepted.sum(), r.accepted_residual_max.max()); print(r[~r.accepted].run.tolist())
