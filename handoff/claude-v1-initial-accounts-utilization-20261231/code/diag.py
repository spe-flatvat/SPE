import pandas as pd, numpy as np, sys, glob, os
root='/home/claude/h12/st4/runs'
ys=[2027,2030,2032,2035,2040,2050,2060,2075]
for d in sys.argv[1:]:
    k=pd.read_csv(f'{root}/{d}/Kernel_ON_Annual.csv').set_index('year')
    f=lambda c,dig=1:[round(float(k.loc[y,c]),dig) if y in k.index and c in k else None for y in ys]
    r=(k.desired_real/k.capacity)
    mr=lambda a,b: round(float(r.loc[a:b].mean()),3) if a<=k.index.max() else None
    over=int((r.loc[2030:]>1.0005).sum())
    print(f'== {d} last={k.index.max()} d/c {[round(float(r.loc[y]),3) if y in r.index else None for y in ys]} mean30-50={mr(2030,2050)} mean51-75={mr(2051,2075)} years>1 {over}')
    print('  cap',f('capacity',0),'K',f('capital_close',0))
    print('  Y',f('real_gdp',0),'I_firm',f('I_firm',0),'repl/dep', [round(float(k.loc[y,"capital_firm_replacement_real"]+k.loc[y,"capital_firm_expansion_real"])/float(k.loc[y,"depreciation_real"]*0.6837),2) if y in k.index else None for y in ys])
    print('  C_mkt_real',[round(float(k.loc[y,"HH_market_consumption"]/k.loc[y,"defl"])) if y in k.index else None for y in ys],'G_real',[round(float((k.loc[y,"G_cash"]+k.loc[y,"G_noncash_cfc"])/k.loc[y,"defl"])) if y in k.index else None for y in ys],'X_real',[round(float(k.loc[y,"X"]/k.loc[y,"defl"])) if y in k.index else None for y in ys])
