"""30-year window: compare the first years of the 50-year runs with independently run shorter-horizon controls
(END=2045, SPE_RESEARCH_END=2055) and the independent 30-year runs (END=2056), value for value.  -> out/Period_Check.csv"""
from pathlib import Path
import pandas as pd
H=Path('/home/claude/h6')
rows=[]
for p in ('SQ','F','N3'):
    for t in ('Kernel_ON_Annual','Volume_Measure_Annual','Credit_Annual','Government_Market','ROW_Funding','HH_Asset_Annual','Cash_Annual','External_Finance_Annual','Investment_Price_Annual'):
        x=pd.read_csv(H/f'st/runs/X_R_CTL_{p}/{t}.csv'); y=pd.read_csv(H/f'st/runs/X_INT_{p}/{t}.csv')
        x=x[x.year<=2045].reset_index(drop=True); y=y[y.year<=2045].reset_index(drop=True)
        cols=[c for c in x.columns if c in y.columns]
        rows.append(dict(policy=p,table=t,rows=len(x),columns=len(cols),equal=bool(len(x)==len(y) and len(cols)==len(x.columns) and all(x[c].equals(y[c]) if x[c].dtype==y[c].dtype else x[c].astype(float).equals(y[c].astype(float)) for c in cols))))
for p in ('SQ','F','N3'):
    for t in ('Kernel_ON_Annual','Volume_Measure_Annual','Credit_Annual','Government_Market','ROW_Funding','HH_Asset_Annual','Cash_Annual','External_Finance_Annual','Investment_Price_Annual'):
        x=pd.read_csv(H/f'st/runs/X_H30_{p}/{t}.csv'); y=pd.read_csv(H/f'st/runs/X_INT_{p}/{t}.csv')
        x=x[x.year<=2056].reset_index(drop=True); y=y[y.year<=2056].reset_index(drop=True)
        cols=[c for c in x.columns if c in y.columns]
        rows.append(dict(policy=p,table=t,rows=len(x),columns=len(cols),last_year=int(x.year.max()),run='30y_END2056',equal=bool(len(x)==len(y) and len(cols)==len(x.columns) and all(x[c].equals(y[c]) if x[c].dtype==y[c].dtype else x[c].astype(float).equals(y[c].astype(float)) for c in cols))))
d=pd.DataFrame(rows); d.to_csv(H/'out/Period_Check.csv',index=False); print(d.fillna({'run':'END2045'}).groupby(['run','policy']).equal.agg(['sum','count']))
