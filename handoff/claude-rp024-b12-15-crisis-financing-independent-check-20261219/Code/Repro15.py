"""B12-15 ON再現（固定ランナー無改変・各1回）の出力と、B12-14固定原本の比較。数値差・バイト差・行順を区別。
使い方: python3 -I Repro15.py <B12-14原本dir> <再実行native dir> <出力dir>   許容: 数値 絶対1e-9/相対1e-12（事前宣言、事後緩和なし）"""
import sys, os, io, json, hashlib, math
import pandas as pd, numpy as np
D14, RUN, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True)
ROUTES=('A_NEGATIVE_M05','C_NEGATIVE_M05','C_BASE_1PCT'); RISKS=('TAIWAN','NANKAI','COMPOUND')
rows=[]
def cmp_df(a,b):
    if a.shape!=b.shape or list(a.columns)!=list(b.columns): return None
    mx=0.0; nstr=0
    for c in a.columns:
        if pd.api.types.is_numeric_dtype(a[c]) and pd.api.types.is_numeric_dtype(b[c]):
            x=a[c].to_numpy(float); y=b[c].to_numpy(float)
            m=np.isnan(x)&np.isnan(y); d=np.abs(x-y); d[m]=0; d[np.isnan(d)]=np.inf
            mx=max(mx,float(d.max()) if len(d) else 0.0)
        else: nstr+=int((a[c].astype(str).to_numpy()!=b[c].astype(str).to_numpy()).sum())
    return mx,nstr
n_ok=0
for r in ROUTES:
    A=pd.read_csv(f'{RUN}/B113_reallocation__{r}/Annual_BASE.csv'); F=pd.read_csv(f'{RUN}/B113_reallocation__{r}/Fiscal_BASE.csv')
    for k in RISKS:
        for kind,src in (('Annual',A),('Fiscal',F)):
            fn=f'Native_{kind}_{r}__{k}.csv'; dl=pd.read_csv(os.path.join(D14,fn))
            sub=src[src.risk_case==k].reset_index(drop=True)
            dlb=open(os.path.join(D14,fn),'rb').read()
            # order-insensitive: align on keys
            keys=['condition','path','risk_case','policy','year']+(['scope'] if kind=='Fiscal' else [])
            a=sub.sort_values(keys).reset_index(drop=True); b=dl.sort_values(keys).reset_index(drop=True)
            res=cmp_df(a,b)
            same_order=sub.equals(dl) if sub.shape==dl.shape else False
            import csv as _csv
            rl=open(f'{RUN}/B113_reallocation__{r}/{"Annual" if kind=="Annual" else "Fiscal"}_BASE.csv',encoding='utf-8').read().splitlines()
            hh=next(_csv.reader([rl[0]])); ri=hh.index('risk_case')
            rawsub=[l for l in rl[1:] if next(_csv.reader([l]))[ri]==k]
            dlines=dlb.decode('utf-8').splitlines()
            byte_same=(dlines[0]==rl[0] and dlines[1:]==rawsub)
            ok=res is not None and res[0]<=1e-9 and res[1]==0
            n_ok+=ok
            rows.append(dict(route=r,risk=k,file=fn,rows=len(dl),max_num_diff=None if res is None else res[0],string_diffs=None if res is None else res[1],same_row_order=same_order,raw_row_text_identical=byte_same,status='PASS' if ok else 'FAIL'))
Df=pd.DataFrame(rows); Df.to_csv(os.path.join(OUT,'Reproduction_Comparison.csv'),index=False)
print(Df.to_string()); print('series PASS files',n_ok,len(Df))
# schedule / validation / dependencies
sv=[]
for r in ROUTES:
    for nm,dn in (('Schedule','Schedule.json'),('Validation','Validation.json'),('Dependencies','Dependencies.json')):
        a=json.load(open(f'{RUN}/B113_reallocation__{r}/{dn}')); b=json.load(open(os.path.join(D14,f'{r}_{nm}.json')))
        sv.append(dict(route=r,file=f'{r}_{nm}.json',equal=(a==b)))
print(pd.DataFrame(sv)); pd.DataFrame(sv).to_csv(os.path.join(OUT,'Reproduction_Json_Comparison.csv'),index=False)
# internal VAT_OFF vs Internal_VAT csv (auxiliary, counted separately)
for r in ROUTES:
    v=pd.read_csv(f'{RUN}/B113_reallocation__{r}/Annual_VAT_OFF.csv'); i=pd.read_csv(os.path.join(D14,f'Internal_VAT_{r}.csv')); print('Internal_VAT',r,v.shape,i.shape,list(i.columns))

iv=[]
for r in ROUTES:
    v=pd.read_csv(f'{RUN}/B113_reallocation__{r}/Annual_VAT_OFF.csv'); i=pd.read_csv(os.path.join(D14,f'Internal_VAT_{r}.csv'))
    keys=['condition','path','risk_case','policy','year']
    m=v.merge(i,on=keys,suffixes=('','_d'))
    d=max((m[c]-m[c+'_d']).abs().max() for c in ('real_gdp_trn','nominal_gdp_trn'))
    iv.append(dict(route=r,rows=len(m),max_diff=d,status='PASS' if len(m)==90 and d<=1e-9 else 'FAIL'))
pd.DataFrame(iv).to_csv(os.path.join(OUT,'Reproduction_Internal_VAT_Auxiliary.csv'),index=False); print(pd.DataFrame(iv))
