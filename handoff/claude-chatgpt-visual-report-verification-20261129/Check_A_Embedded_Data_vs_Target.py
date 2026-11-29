import json,csv,collections,math,sys
D=json.load(open('/tmp/cg/data.json'))
T='/tmp/tg/handoff/chatgpt-common-economic-fiscal-comparison-20261129/Annual_Comparison.csv'
R=list(csv.DictReader(open(T,encoding='utf-8')))
tk={(r['policy'],r['condition'],int(r['year']),r['scope']):r for r in R}
dk=collections.Counter((r['p'],r['c'],r['y'],r['s']) for r in D)
print('target keys',len(tk),'html keys',len(dk),'dups',sum(1 for v in dk.values() if v>1))
print('key set equal',set(tk)==set(dk))
print('cond values target',collections.Counter(r['condition'] for r in R),collections.Counter(r['price_risk_condition'] for r in R))
fields=[k for k in D[0] if k not in('p','c','y','s')]
amap={'nominal_gdp':'nominal_gdp_trn'}
n=0;bad=[];na_mis=[];maxrel=0;maxabs=0;pf=collections.Counter()
for r in D:
    t=tk.get((r['p'],r['c'],r['y'],r['s']))
    if not t: continue
    for f in fields:
        tf=amap.get(f,f); tv=t[tf]; hv=r[f]; n+=1
        if tv in('N/A',''):
            if hv is not None: na_mis.append((r['p'],r['c'],r['y'],r['s'],f,hv,tv)); pf[f]+=1
            continue
        if hv is None: bad.append((r['p'],r['c'],r['y'],r['s'],f,'None',tv)); pf[f]+=1; continue
        a=float(tv); b=float(hv); d=abs(a-b)
        maxabs=max(maxabs,d)
        if d>1e-6*max(1,abs(a)): bad.append((r['p'],r['c'],r['y'],r['s'],f,hv,tv)); pf[f]+=1
print('compared',n,'value mismatches',len(bad),'NA-handling mismatches',len(na_mis),'maxabs',maxabs)
print(bad[:10]); print(na_mis[:10]); print(pf)
