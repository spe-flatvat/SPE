"""Independent comparison of our reruns with the Work annual table and preserved originals (read only)."""
import sys, csv, hashlib
from pathlib import Path
import pandas as pd, numpy as np
H=Path('/home/claude/h5'); F=H/'src/chatgpt-v1-real-financial-growth-integration-20261230'
sys.path.insert(0,str(H/'src/chatgpt-v1-real-growth-response-plus-20261230'))
W=pd.read_csv(F/'Annual.csv')
MAP={'real_gdp':('Volume_Measure_Annual','real_gdp_constant_price'),'real_volume':('Kernel_ON_Annual','real_volume'),'nominal_gdp':('Kernel_ON_Annual','gdp_nominal'),'real_capacity':('Kernel_ON_Annual','capacity'),
 'formation':('Kernel_ON_Annual','formation_real'),'real_capital_close':('Kernel_ON_Annual','capital_close'),'household_income':('Kernel_ON_Annual','HH_disposable'),
 'real_desired':('Kernel_ON_Annual','desired_real'),'export_claim_close':('External_Finance_Annual','closing_export_claim'),
 'nfc_credit_approval':('Credit_Annual','approved_nfc'),'nfc_loan_arrears':('Credit_Annual','arrears_nfc_close'),
 'government_debt':('Kernel_ON_Annual','gg_debt'),'hh_deposits':('Kernel_ON_Annual','DEP_HH')}
rows=[]
for case,run in [('JOIN_SQ','rt_join/runs/X_MC_JOIN_SQ'),('JOIN_F','rt_join/runs/X_MC_JOIN_F'),('JOIN_N3','rt_join/runs/X_MC_JOIN_N3'),('RC50_F','rt_rc/runs/X_RC50_F'),('RC50_N3','rt_rc/runs/X_RC50_N3')]:
    w=W[W.case==case].set_index('year')
    cache={}
    for key,(tab,col) in MAP.items():
        t=cache.setdefault(tab,pd.read_csv(H/run/(tab+'.csv')).set_index('year'))
        if col not in t or key not in w: continue
        a,b=w[key].align(t[col],join='inner'); d=(a-b).abs()
        d=d.dropna()
        rows.append(dict(case=case,metric=key,years=len(d),max_abs_difference=d.max(),max_relative=(d/b.loc[d.index].abs().clip(lower=1)).max()))
r=pd.DataFrame(rows); r.to_csv(H/'out/Independent_vs_Work_Annual.csv',index=False,float_format='%.3e')
print(r.groupby('case')[['years','max_abs_difference','max_relative']].max())
print(r.sort_values('max_abs_difference',ascending=False).head(8).to_string(index=False))
# preserved originals: byte identity, else numeric gap
rows=[]
idx={x['path']:(int(x['bytes']),x['sha256']) for x in csv.DictReader(open(H/'src/chatgpt-v1-market-circulation-integration-20261230/Raw_Index.csv'))}
def numeric_gap(a,b):
    if list(a.columns)!=list(b.columns): return 'columns'
    n=min(len(a),len(b)); a=a.iloc[:n]; b=b.iloc[:n]; worst=0.
    for c in a:
        if pd.api.types.is_numeric_dtype(a[c]) and pd.api.types.is_numeric_dtype(b[c]):
            x=(a[c].astype(float)-b[c].astype(float)).abs()/b[c].astype(float).abs().clip(lower=1)
            if x.notna().any(): worst=max(worst,float(x.max()))
        elif not a[c].astype(str).equals(b[c].astype(str)): return f'text:{c}'
    return worst
for p in ('SQ','F','N3'):
    d=H/f'rt_join/runs/X_MC_JOIN_{p}'
    for f in sorted(d.glob('*.csv')):
        k=f'runs/X_MC_JOIN_{p}/{f.name}'; b=f.read_bytes()
        rows.append(dict(case=f'JOIN_{p}',file=f.name,reference='market-circulation Raw_Index SHA-256',byte_identical=(len(b),hashlib.sha256(b).hexdigest())==idx.get(k),indexed_bytes=idx.get(k,(None,))[0],our_bytes=len(b),numeric_gap=''))
    w=F/f'Raw/JOIN_{p}'
    for f in sorted(w.glob('*.csv')):
        g=d/f.name
        for r_ in rows:
            if r_['case']==f'JOIN_{p}' and r_['file']==f.name and not r_['byte_identical']:
                r_['numeric_gap']=numeric_gap(pd.read_csv(f),pd.read_csv(g))
for w in sorted((F/'Raw').glob('RC50_*')):
    d=H/f'rt_rc/runs/X_{w.name}'
    for f in sorted(w.glob('*.csv')):
        g=d/f.name; same=g.read_bytes()==f.read_bytes(); gap=''; note=''
        if not same:
            a,b=pd.read_csv(f),pd.read_csv(g); gap=numeric_gap(a,b); note=f'preserved rows {len(a)}, ours {len(b)}'
        rows.append(dict(case=w.name,file=f.name,reference='preserved Work original',byte_identical=same,indexed_bytes=len(f.read_bytes()),our_bytes=g.stat().st_size,numeric_gap=gap,note=note))
r=pd.DataFrame(rows); r.to_csv(H/'out/Independent_vs_Work_Files.csv',index=False)
print(r.groupby('case').byte_identical.agg(['sum','count']))
print(r[(~r.byte_identical)&(r.numeric_gap.astype(str)!='')][['case','file','numeric_gap','note']].head(12).to_string(index=False))
