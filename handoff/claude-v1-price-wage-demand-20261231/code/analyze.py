"""Annual tables, response tables, price-shock tables and checks.  -> out/*.csv"""
import json, glob
from pathlib import Path
import numpy as np, pandas as pd
H=Path('/home/claude/h9'); OUT=H/'out'; H8=Path('/home/claude/h8'); H6=Path('/home/claude/h6'); H5=Path('/home/claude/h5')
W=pd.read_csv(H5/'src/chatgpt-v1-real-financial-growth-integration-20261230/Annual.csv')
def rd(d,n): return pd.read_csv(d/(n+'.csv')).set_index('year')
def ok(d): return (d/'External_Finance_Annual.csv').exists() and (d/'Volume_Measure_Annual.csv').exists()
def col(k,n): return k[n].fillna(0.0) if n in k else pd.Series(0.0,index=k.index)
def from_run(d):
    k=rd(d,'Kernel_ON_Annual'); v=rd(d,'Volume_Measure_Annual'); c=rd(d,'Credit_Annual'); e=rd(d,'External_Finance_Annual'); P=k.defl
    labour=k.b10_labor_index
    unexec=col(k,'STRUCT_gov_unexecuted'); m=col(k,'capital_import_share')
    volume=k.desired_volume if 'desired_volume' in k else k.desired_real
    sh=k.F_fin_repl+k.F_fin_exp
    dep=k.DEP_HH/P
    out=pd.DataFrame({'nominal_gdp':k.gdp_nominal,'real_gdp':v.real_gdp_constant_price,'household_income':k.HH_disposable,'household_income_real':k.HH_disposable/P,
      'market_consumption':v.market_volume_constant_price,'saving_real':k.HH_saving/P,'saving_rate_pct':100*k.HH_saving/k.HH_disposable,'deposits_real':dep,
      'wage_bill':k.wage_bill,'real_wage_per_labour':k.wage_bill/P/labour,'labour_share_pct':100*k.wage_bill/k.gdp_nominal,
      'operating_surplus_share_pct':100*(k.os_nfc+k.os_fin)/k.gdp_nominal,
      'price_level':P,'inflation_pct':100*(P/P.shift()-1),'policy_rate_pct':100*col(k,'PW_policy_rate').where(col(k,'PW_policy_rate')>0,.015),
      'real_policy_rate_pct':100*(col(k,'PW_policy_rate').where(col(k,'PW_policy_rate')>0,.015)-(P/P.shift()-1)),
      'firm_investment':k.capital_firm_real,'invest_intended':(k.F_repl_wanted+k.F_exp_wanted)/P,'invest_funded':sh/P,
      'borrow_executed':c.executed_nfc,'nfc_arrears':c.arrears_nfc_close,'capital_close':k.capital_close,'capacity':k.capacity,
      'utilization_pct':100*k.real_volume/k.capacity,'realised_real':k.real_volume,
      'desired_real':volume-(1-m)*unexec/P,'desired_over_capacity':(volume-(1-m)*unexec/P)/k.capacity,
      'government_orders':(k.G_cash+k.G_noncash_cfc+k.I_gg)/P,'gov_unexecuted':unexec/P,'gov_price_factor':col(k,'PW_gov_factor').where(col(k,'PW_gov_factor')>0,1.0),
      'government_unpaid':k.AP_GOV,'government_debt_ratio_pct':100*k.gg_debt/k.gdp_nominal,'exports_real':k.X/P,'imports_real':k.M/P,
      'export_claim':e.closing_export_claim})
    return out.loc[2027:]
VERS={'GROWTH':str(H8/'st/runs/X_G_{p}'),'PW':str(H/'st/runs/X_P_PW_{p}'),'PWR':str(H/'st/runs/X_P_PWR_{p}'),'CLAUDE_STRUCT':str(H6/'st/runs/X_INT_{p}'),'WORK':str(H5/'rt_rc/runs/X_RC50_{p}')}
def from_old(case,ext):
    g=W[W.case.isin([case,ext])].drop_duplicates('year').sort_values('year').set_index('year')
    g=g.rename(columns={'real_market_hh_consumption':'market_consumption','real_firm_formation':'firm_investment','real_capital_close':'capital_close',
        'real_capacity':'capacity','nfc_credit_execution':'borrow_executed','export_claim_close':'export_claim'})
    g['utilization_pct']=100*g.utilization; g['desired_real']=g.real_desired; g['desired_over_capacity']=g.real_desired/g.capacity
    return g.loc[2027:]
KEYS=list(from_run(Path(VERS['GROWTH'].format(p='SQ'))).columns)
data=[]
for p in ('SQ','F','N3'):
    data.append(from_old(f'V1_{p}',f'V1EXT_{p}').reset_index().assign(version='V1',policy=p))
    for n,path in VERS.items():
        d=Path(path.format(p=p))
        if ok(d): data.append(from_run(d).reset_index().assign(version=n,policy=p))
        else: print('MISSING',n,p)
for d in sorted(glob.glob(str(H/'st/runs/X_[DWS]_*')))+sorted(glob.glob(str(H/'st_b/runs/X_A_*'))):
    d=Path(d); n=d.name[2:]; p=n.rsplit('_',1)[1]
    if ok(d): data.append(from_run(d).reset_index().assign(version=n.rsplit('_',1)[0],policy=p))
    else: print('not completed',d.name)
for n in ('S_WORKCOEF',):
    d=H8/f'st/runs/X_{n}_N3'
    if ok(d): data.append(from_run(d).reset_index().assign(version=n,policy='N3'))
wn=pd.read_csv(H8/'work_new/Annual.csv'); wn=wn[(wn.version=='NEW50')&(wn.year>=2027)].copy()
wn['household_income_real']=wn.household_income/wn.price_level; wn['version']='WORK_NEW'
data.append(wn)
data=pd.concat(data).reindex(columns=['version','policy','year']+KEYS)
data.to_csv(OUT/'Annual.csv',index=False,float_format='%.6f')
rows=[]
for (v,p),g in data.groupby(['version','policy']):
    g=g.set_index('year')[KEYS].apply(pd.to_numeric,errors='coerce')
    for label in ('2035','2056','2075'):
        if int(label) in g.index: rows.append(dict(version=v,policy=p,period=label,**g.loc[int(label)].to_dict()))
    if g.index.max()==2075:
        rows.append(dict(version=v,policy=p,period='cum2027_2075',**g.sum(min_count=1).to_dict()))
pd.DataFrame(rows).to_csv(OUT/'Summary.csv',index=False,float_format='%.4f')
# price shock: +5 log points on 2035 inflation, difference from the matching run without the shock
SH=['price_level','market_consumption','firm_investment','government_orders','exports_real','imports_real','desired_real','desired_over_capacity','household_income_real','real_wage_per_labour','deposits_real','saving_real','policy_rate_pct','capacity']
ctl={'OFF':H8/'st/runs/X_G_SQ','WEALTH':H/'st/runs/X_K_WEALTH','WAGE':H/'st/runs/X_K_WAGE','RATE':H/'st/runs/X_K_RATE','RR':H/'st/runs/X_K_RR','PWR':H/'st/runs/X_K_PWR'}
rows=[]
for n,c in ctl.items():
    d=H/f'st/runs/X_H_{n}'
    if not (ok(c) and ok(d)): print('missing shock',n); continue
    a=from_run(c)[SH]; b=from_run(d)[SH]; ys=[2034,2035,2036,2040,2045]
    x=b.loc[ys]-a.loc[ys]
    for k in ('price_level','market_consumption','firm_investment','government_orders','exports_real','imports_real','desired_real','household_income_real','real_wage_per_labour','deposits_real','capacity'):
        x[k+'_pct']=100*x[k]/a.loc[ys,k]
    rows.append(x.reset_index().assign(case=n))
pd.concat(rows).to_csv(OUT/'Price_Shock.csv',index=False,float_format='%.6f')
# +1 trillion yen responses at 2035 (t=0,1,5,10)
RC=['real_gdp','market_consumption','invest_intended','firm_investment','capital_close','capacity','desired_over_capacity','imports_real','exports_real','government_orders','price_level','borrow_executed']
def resp(d):
    k=rd(d,'Kernel_ON_Annual'); x=from_run(d)[RC].copy(); x['government_debt']=k.gg_debt; return x
rows=[]
for p in ('SQ','F','N3'):
    for label,base,pre,root in (('PWR',H/f'st/runs/X_P_PWR_{p}','R',H/'st/runs'),('GROWTH',H8/f'st/runs/X_R_CTL_{p}','R',H8/'st/runs')):
        if not ok(base): continue
        b=resp(base)
        for shock,n in (('GOV_INVEST_+1','ORD'),('HH_BENEFIT_+1','INC')):
            d=root/f'X_{pre}_{n}_{p}'
            if ok(d):
                x=resp(d); ys=[y for y in (2034,2035,2036,2040,2045) if y in x.index]
                rows.append((x.loc[ys]-b.loc[ys]).reset_index().assign(set=label,policy=p,shock=shock))
            else: print('missing response',label,p,n)
pd.concat(rows).to_csv(OUT/'Response_Annual.csv',index=False,float_format='%.6f')
rank=[]
for v,g in data.groupby('version'):
    for metric in ('real_gdp','market_consumption','household_income_real','firm_investment','capital_close'):
        x=g.pivot_table(index='year',columns='policy',values=metric,aggfunc='first').dropna()
        if x.shape[1]<3 or not len(x): continue
        for label,val in (('cum',x.sum()),('end',x.iloc[-1])):
            rank.append(dict(version=v,metric=metric,period=label,SQ=val.SQ,F=val.F,N3=val.N3,order=' > '.join(val.sort_values(ascending=False).index)))
pd.DataFrame(rank).to_csv(OUT/'Policy_Order.csv',index=False,float_format='%.3f')
# accounting and solver checks on every run of this study
checks=[]
for d in sorted(glob.glob(str(H/'st/runs/X_*'))+glob.glob(str(H/'st_b/runs/X_*'))):
    d=Path(d); row=dict(stage=d.parent.parent.name,run=d.name,completed=ok(d))
    if ok(d):
        k=rd(d,'Kernel_ON_Annual').loc[2027:]; v=rd(d,'Volume_Measure_Annual'); c=rd(d,'Credit_Annual').loc[2027:]
        it=pd.read_csv(d/'Iterations.csv')
        if 'phase' in it: it=it[it.phase.isna()]
        t=it.groupby('year').tail(1)
        roll=k.capital_close-(k.capital_open-k.depreciation_real+k.formation_real-k.b10_damage+k.b10_repair)
        m=col(k,'capital_import_share'); u=(1-m)*col(k,'STRUCT_gov_unexecuted')/k.defl
        vol=k.desired_volume if 'desired_volume' in k else k.desired_real
        row.update(last_year=int(k.index.max()),accepted_residual_max=t.residual_vector.map(lambda s:max(map(abs,json.loads(s)))).max(),
            capital_roll_max=roll.abs().max(),capital_carry_max=(k.capital_open-k.capital_close.shift()).abs().max(),
            expenditure_identity_max=v.gdp_components_residual.abs().max(),sector_balance_sum_max=k[[x for x in k if x.startswith('NL_')]].sum(axis=1).abs().max(),
            output_identity_volume_max=(k.real_volume-np.minimum(k.capacity,vol-u)).abs().max(),
            executed_minus_approved_max=(c.executed_nfc-c.approved_nfc).max(),approved_minus_demand_max=(c.approved_nfc-c.demand_nfc).max(),
            years_at_capacity=int(((k.real_volume-k.capacity).abs()<1e-6).sum()),years=len(k))
        inv=d/'Bank_Interest_Invoices.csv'
        if inv.exists():
            x=pd.read_csv(inv); row['interest_accrued_minus_cash_minus_unpaid_max']=(x.accrued-x.cash-x.unpaid).abs().max()
    checks.append(row)
ch=pd.DataFrame(checks); ch.to_csv(OUT/'Checks.csv',index=False,float_format='%.6g')
print(ch.to_string(index=False))
