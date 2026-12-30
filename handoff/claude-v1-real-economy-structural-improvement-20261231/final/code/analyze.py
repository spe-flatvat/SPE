"""Annual tables, response tables, identity checks for the structural study.  -> out/*.csv"""
import json, glob
from pathlib import Path
import numpy as np, pandas as pd
H=Path('/home/claude/h6'); OUT=H/'out'; H5=Path('/home/claude/h5')
W=pd.read_csv(H5/'src/chatgpt-v1-real-financial-growth-integration-20261230/Annual.csv')
KEYS=['nominal_gdp','real_gdp','household_income','market_consumption','firm_investment','total_formation','capital_close','capacity','utilization_pct',
      'desired_real','realised_real','desired_over_capacity','price_level','operating_surplus_share','nfc_surplus','cfc','cfc_share','credit_execution','government_unpaid','export_claim','exports_real','government_orders','gov_unexecuted']
def rd(d,n): return pd.read_csv(d/(n+'.csv')).set_index('year')
def ok(d): return (d/'External_Finance_Annual.csv').exists() and (d/'Volume_Measure_Annual.csv').exists()
def from_run(d):
    k=rd(d,'Kernel_ON_Annual'); v=rd(d,'Volume_Measure_Annual'); c=rd(d,'Credit_Annual'); e=rd(d,'External_Finance_Annual'); P=k.defl
    return pd.DataFrame({'nominal_gdp':k.gdp_nominal,'real_gdp':v.real_gdp_constant_price,'household_income':k.HH_disposable,
        'market_consumption':v.market_volume_constant_price,'firm_investment':k.capital_firm_real,'total_formation':k.formation_real,'capital_close':k.capital_close,
        'capacity':k.capacity,'utilization_pct':100*k.real_volume/k.capacity,'desired_real':k.desired_real,'realised_real':k.real_volume,
        'desired_over_capacity':k.desired_real/k.capacity,'price_level':P,'operating_surplus_share':(k.os_nfc+k.os_fin)/k.gdp_nominal,'nfc_surplus':k.os_nfc,
        'cfc':k.cfc_model_nominal,'cfc_share':k.cfc_model_nominal/k.gdp_nominal,'credit_execution':c.executed_nfc,'government_unpaid':k.AP_GOV,
        'export_claim':e.closing_export_claim,'exports_real':k.X/P,'government_orders':(k.G_cash+k.G_noncash_cfc+k.I_gg)/P,
        'gov_unexecuted':k.get('STRUCT_gov_unexecuted',0.0)/P if 'STRUCT_gov_unexecuted' in k else 0.0}).loc[2027:]
def from_work(case,ext):
    g=W[W.case.isin([case,ext])].drop_duplicates('year').sort_values('year').set_index('year')
    g=g.rename(columns={'real_market_hh_consumption':'market_consumption','real_firm_formation':'firm_investment','real_capital_close':'capital_close',
        'real_capacity':'capacity','nfc_credit_execution':'credit_execution','export_claim_close':'export_claim'})
    g['utilization_pct']=100*g.utilization; g['desired_over_capacity']=g.real_desired/g.capacity; g['desired_real']=g.real_desired
    return g.reindex(columns=KEYS).loc[2027:]
VERS={'WORK':H5/'rt_rc/runs/X_RC50_{p}','CLAUDE_PREV':H5/'rt_rev/runs/X_DS100_{p}','STRUCT':H/'st/runs/X_INT_{p}'}
data=[]
for p in ('SQ','F','N3'):
    data.append(from_work(f'V1_{p}',f'V1EXT_{p}').reset_index().assign(version='V1',policy=p))
    for n,path in VERS.items():
        d=Path(str(path).format(p=p))
        if ok(d): data.append(from_run(d).reset_index().assign(version=n,policy=p))
for d in sorted(glob.glob(str(H/'st/runs/X_[DSN]*_SQ'))):
    d=Path(d); n=d.name[2:-3]
    if ok(d) and not n.startswith('SMOKE'): data.append(from_run(d).reset_index().assign(version=n,policy='SQ'))
data=pd.concat(data)[['version','policy','year']+KEYS]
data.to_csv(OUT/'Annual.csv',index=False,float_format='%.6f')
# summary: 30th year, 50th year, cumulative
rows=[]
for (v,p),g in data.groupby(['version','policy']):
    g=g.set_index('year')
    for label,sel in (('y2056',g.loc[[2056]] if 2056 in g.index else None),('y2075',g.loc[[2075]] if 2075 in g.index else None),('cum2027_2075',g if g.index.max()==2075 else None)):
        if sel is None: continue
        r=sel[KEYS].apply(pd.to_numeric,errors='coerce')
        r=r.sum(min_count=1) if label.startswith('cum') else r.iloc[0]
        rows.append(dict(version=v,policy=p,period=label,**r.to_dict()))
pd.DataFrame(rows).to_csv(OUT/'Summary.csv',index=False,float_format='%.4f')
# responses: shock minus its own control, same stage
RC=['real_gdp','market_consumption','total_formation','firm_investment','capital_close','capacity','exports_real','government_orders','price_level','nominal_gdp','household_income','government_unpaid','credit_execution']
def resp(d):
    k=rd(d,'Kernel_ON_Annual'); x=from_run(d)[RC].copy()
    for a,b in (('hh_saving_nominal','HH_saving'),('hh_deposits_nominal','DEP_HH'),('hh_consumption_nominal','HH_consumption'),('government_debt','gg_debt'),('private_scale','RAT_scale')): x[a]=k[b]
    return x.loc[2027:]
rows=[]; ctl=[]
for p in ('SQ','F','N3'):
    base=H/f'st/runs/X_R_CTL_{p}'
    if not ok(base): continue
    b=resp(base); ctl.append(b.reset_index().assign(policy=p))
    for shock,n in (('GOV_INVEST_+1','ORD'),('HH_BENEFIT_+1','INC')):
        d=H/f'st/runs/X_R_{n}_{p}'
        if ok(d): rows.append((resp(d)-b).loc[2034:].reset_index().assign(policy=p,shock=shock))
rows=[x.assign(set='STRUCT') for x in rows]
S=H/'st_slack/runs'
if ok(S/'X_L_CTL_SQ'):
    b=resp(S/'X_L_CTL_SQ'); ctl.append(b.reset_index().assign(policy='SQ_slack'))
    for shock,n in (('GOV_INVEST_+1','ORD'),('HH_BENEFIT_+1','INC')):
        d=S/f'X_L_{n}_SQ'
        if ok(d): rows.append((resp(d)-b).loc[2034:].reset_index().assign(policy='SQ',shock=shock,set='STRUCT_SLACK'))
old=pd.read_csv(H5/'out/Response_Annual.csv')
old=old[old.set.isin(['CURRENT','SLACK_DIAG'])].rename(columns={'export_delivered':'exports_real','gov_orders':'government_orders','price':'price_level','household_income_nominal':'household_income'})
old=old.assign(policy='SQ',set=old.set.map({'CURRENT':'WORK','SLACK_DIAG':'WORK_SLACK'}))
if rows:
    rows.append(old)
if rows:
    pd.concat(rows).to_csv(OUT/'Response_Annual.csv',index=False,float_format='%.6f'); pd.concat(ctl).to_csv(OUT/'Response_Controls.csv',index=False,float_format='%.6f')
# identities, residuals, commonality
checks=[]
for d in sorted(glob.glob(str(H/'st/runs/X_*'))+glob.glob(str(H/'st_slack/runs/X_*'))):
    d=Path(d); row=dict(run=d.name,completed=ok(d))
    if ok(d):
        k=rd(d,'Kernel_ON_Annual'); v=rd(d,'Volume_Measure_Annual'); k=k.loc[2027:]
        it=pd.read_csv(d/'Iterations.csv')
        if 'phase' in it: it=it[it.phase.isna()]
        t=it.groupby('year').tail(1)
        roll=k.capital_close-(k.capital_open-k.depreciation_real+k.formation_real-k.b10_damage+k.b10_repair)
        unexec=(1-k.capital_import_share)*k['STRUCT_gov_unexecuted']/k.defl if 'STRUCT_gov_unexecuted' in k else 0
        row.update(last_year=int(k.index.max()),accepted_residual_max=t.residual_vector.map(lambda s:max(map(abs,json.loads(s)))).max(),
            capital_roll_max=roll.abs().max(),capital_carry_max=(k.capital_open-k.capital_close.shift()).abs().max(),
            expenditure_identity_max=v.gdp_components_residual.abs().max(),
            output_minus_min_capacity_demand_max=(k.real_volume-np.minimum(k.capacity,k.desired_real-unexec)).abs().max(),
            sector_balance_sum_max=k[[c for c in k if c.startswith('NL_')]].sum(axis=1).abs().max(),
            years_at_capacity=int(((k.real_volume-k.capacity).abs()<1e-6).sum()),years=len(k))
    checks.append(row)
ch=pd.DataFrame(checks); ch.to_csv(OUT/'Checks.csv',index=False,float_format='%.6g')
print(ch.to_string(index=False))
# policy ordering
rank=[]
for v,g in data.groupby('version'):
    for metric in ('real_gdp','market_consumption','firm_investment','capital_close'):
        x=g.pivot_table(index='year',columns='policy',values=metric,aggfunc='first').dropna()
        if x.shape[1]<3 or not len(x): continue
        for label,val in (('cum',x.sum()),('end',x.iloc[-1])):
            rank.append(dict(version=v,metric=metric,period=label,end_year=int(x.index.max()),SQ=val.SQ,F=val.F,N3=val.N3,order=' > '.join(val.sort_values(ascending=False).index)))
pd.DataFrame(rank).to_csv(OUT/'Policy_Order.csv',index=False,float_format='%.3f')
# 30-year cut vs a run that stops at 2056 is not repeated: the run is annual and recursive (see Period check)

