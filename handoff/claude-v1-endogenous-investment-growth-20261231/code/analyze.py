"""Annual tables, response tables, demand decomposition and checks.  -> out/*.csv"""
import json, glob
from pathlib import Path
import numpy as np, pandas as pd
H=Path('/home/claude/h8'); OUT=H/'out'; H6=Path('/home/claude/h6'); H5=Path('/home/claude/h5')
W=pd.read_csv(H5/'src/chatgpt-v1-real-financial-growth-integration-20261230/Annual.csv')
def rd(d,n): return pd.read_csv(d/(n+'.csv')).set_index('year')
def ok(d): return (d/'External_Finance_Annual.csv').exists() and (d/'Volume_Measure_Annual.csv').exists()
def col(k,n): return k[n] if n in k else pd.Series(0.0,index=k.index)
def from_run(d):
    k=rd(d,'Kernel_ON_Annual'); v=rd(d,'Volume_Measure_Annual'); c=rd(d,'Credit_Annual'); e=rd(d,'External_Finance_Annual'); P=k.defl
    sh=k.F_fin_repl+k.F_fin_exp
    return pd.DataFrame({'nominal_gdp':k.gdp_nominal,'real_gdp':v.real_gdp_constant_price,'household_income':k.HH_disposable,'household_income_real':k.HH_disposable/P,
        'market_consumption':v.market_volume_constant_price,'consumption_desired':k.HH_C_financed/P,'consumption_delivered':k.HH_consumption/P,
        'invest_intended':(k.F_repl_wanted+k.F_exp_wanted)/P,'invest_replacement':k.F_repl_wanted/P,'invest_expansion':k.F_exp_wanted/P,
        'invest_funded':sh/P,'invest_unfunded':k.F_unfunded/P,'invest_undelivered':k.F_undelivered/P,
        'firm_investment':k.capital_firm_real,'total_formation':k.formation_real,'capital_close':k.capital_close,'capacity':k.capacity,
        'desired_real':k.desired_real,'realised_real':k.real_volume,'utilization_pct':100*k.real_volume/k.capacity,'desired_over_capacity':k.desired_real/k.capacity,
        'price_level':P,'import_share':col(k,'capital_import_share'),'imports_real':k.M/P,'exports_real':k.X/P,'export_orders':k.EX_order_nominal/P,
        'operating_surplus_share':(k.os_nfc+k.os_fin)/k.gdp_nominal,'cfc_share':k.cfc_model_nominal/k.gdp_nominal,
        'firm_funds':k.F_fund,'borrow_demand':c.demand_nfc,'borrow_approved':c.approved_nfc,'borrow_executed':c.executed_nfc,'nfc_arrears':c.arrears_nfc_close,
        'government_orders':(k.G_cash+k.G_noncash_cfc+k.I_gg)/P,'gov_unexecuted':col(k,'STRUCT_gov_unexecuted')/P,'government_unpaid':k.AP_GOV,
        'government_debt_ratio':k.gg_debt/k.gdp_nominal,'export_claim':e.closing_export_claim,'hh_deposits_ratio':k.DEP_HH/k.gdp_nominal}).loc[2027:]
def from_work(case,ext):
    g=W[W.case.isin([case,ext])].drop_duplicates('year').sort_values('year').set_index('year')
    g=g.rename(columns={'real_market_hh_consumption':'market_consumption','real_firm_formation':'firm_investment','real_capital_close':'capital_close',
        'real_capacity':'capacity','nfc_credit_execution':'borrow_executed','export_claim_close':'export_claim'})
    g['utilization_pct']=100*g.utilization; g['desired_over_capacity']=g.real_desired/g.capacity; g['desired_real']=g.real_desired
    return g.loc[2027:]
VERS={'WORK':str(H5/'rt_rc/runs/X_RC50_{p}'),'CLAUDE_STRUCT':str(H6/'st/runs/X_INT_{p}'),'GROWTH':str(H/'st/runs/X_G_{p}')}
data=[]
for p in ('SQ','F','N3'):
    data.append(from_work(f'V1_{p}',f'V1EXT_{p}').reset_index().assign(version='V1',policy=p))
    for n,path in VERS.items():
        d=Path(path.format(p=p))
        if ok(d): data.append(from_run(d).reset_index().assign(version=n,policy=p))
# C_ runs come from the corrected stage (st2); the first C_/K_ runs in st/ did not reach the funding route and are not used
for d in sorted(glob.glob(str(H/'st/runs/X_[DSX]_*')))+sorted(glob.glob(str(H/'st2/runs/X_C_*')))+sorted(glob.glob(str(H/'st_w/runs/X_[WD]_*'))):
    d=Path(d); n=d.name[2:]; p=n.rsplit('_',1)[1]
    if ok(d): data.append(from_run(d).reset_index().assign(version=n.rsplit('_',1)[0],policy=p))
KEYS=list(from_run(Path(VERS['GROWTH'].format(p='SQ'))).columns)
# Business Work's fixed delivery (work/chatgpt-handoff ddfedbf4, data/Annual.csv, size and SHA-256 checked): its annual totals, not re-run here
wn=pd.read_csv(H/'work_new/Annual.csv'); wn=wn[(wn.version=='NEW50')&(wn.year>=2027)].copy()
wn['invest_replacement']=wn.replacement_wanted_real; wn['invest_expansion']=wn.expansion_wanted_real; wn['invest_intended']=wn.replacement_wanted_real+wn.expansion_wanted_real
wn['borrow_demand']=wn.credit_demand; wn['borrow_approved']=wn.credit_approval; wn['borrow_executed']=wn.credit_execution; wn['nfc_arrears']=wn.nfc_arrears_close
wn['household_income_real']=wn.household_income/wn.price_level; wn['version']='WORK_NEW'
data.append(wn)
data=pd.concat(data).reindex(columns=['version','policy','year']+KEYS)
data.to_csv(OUT/'Annual.csv',index=False,float_format='%.6f')
SUMCOLS=KEYS
rows=[]
for (v,p),g in data.groupby(['version','policy']):
    g=g.set_index('year')[SUMCOLS].apply(pd.to_numeric,errors='coerce')
    for label,sel in (('y2056',g.loc[[2056]] if 2056 in g.index else None),('y2075',g.loc[[2075]] if 2075 in g.index else None),('cum2027_2075',g if g.index.max()==2075 else None)):
        if sel is None: continue
        r=sel.sum(min_count=1) if label.startswith('cum') else sel.iloc[0]
        rows.append(dict(version=v,policy=p,period=label,**r.to_dict()))
    if g.index.max()==2075:
        rows.append(dict(version=v,policy=p,period='years_below_capacity',utilization_pct=int((g.utilization_pct<99.999).sum()) if g.utilization_pct.notna().any() else np.nan))
pd.DataFrame(rows).to_csv(OUT/'Summary.csv',index=False,float_format='%.4f')
# demand orders relative to capacity (gross orders, before import content)
dec=[]
for n,path in (('CLAUDE_STRUCT',VERS['CLAUDE_STRUCT']),('GROWTH',VERS['GROWTH']),('WORK',VERS['WORK'])):
    for p in ('SQ','F','N3'):
        d=Path(path.format(p=p))
        if not ok(d): continue
        k=rd(d,'Kernel_ON_Annual').loc[2027:]; P=k.defl; cap=k.capacity
        x=pd.DataFrame({'government':(k.G_cash+k.I_gg+col(k,'STRUCT_gov_unexecuted'))/P/cap,'exports':k.EX_order_nominal/P/cap,
            'consumption':k.HH_C_financed/P/cap,'housing':k.HH_I_financed/P/cap,'firm_investment':(k.F_fin_repl+k.F_fin_exp)/P/cap,
            'npish':(k.C_npish+k.I_npish)/P/cap,'own_account':k.G_noncash_cfc/P/cap,'import_share':col(k,'capital_import_share'),'desired_over_capacity':k.desired_real/cap})
        dec.append(x.reset_index().assign(version=n,policy=p))
pd.concat(dec).to_csv(OUT/'Demand_Decomposition.csv',index=False,float_format='%.6f')
# responses
RC=['real_gdp','market_consumption','invest_intended','invest_funded','firm_investment','total_formation','capital_close','capacity','desired_over_capacity','imports_real','exports_real','government_orders','price_level','borrow_demand','borrow_executed']
def resp(d):
    k=rd(d,'Kernel_ON_Annual'); x=from_run(d)[RC].copy()
    for a,b in (('hh_saving_nominal','HH_saving'),('government_debt','gg_debt')): x[a]=k[b]
    return x.loc[2027:]
rows=[]; ctl=[]
sets=[('GROWTH',H/'st/runs','R',p) for p in ('SQ','F','N3')]+[('GROWTH_LOCKED',H/'st2/runs','K','SQ'),('GROWTH_SLACK',H/'st_slack/runs','L','SQ')]
for label,root,pre,p in sets:
    base=root/f'X_{pre}_CTL_{p}'
    if not ok(base): continue
    b=resp(base); ctl.append(b.reset_index().assign(set=label,policy=p))
    for shock,n in (('GOV_INVEST_+1','ORD'),('HH_BENEFIT_+1','INC')):
        d=root/f'X_{pre}_{n}_{p}'
        if ok(d): rows.append((resp(d)-b).loc[2034:].reset_index().assign(set=label,policy=p,shock=shock))
old=pd.read_csv(H6/'out/Response_Annual.csv')
rows.append(old[old.set.isin(['STRUCT'])].assign(set='CLAUDE_STRUCT'))
pd.concat(rows).to_csv(OUT/'Response_Annual.csv',index=False,float_format='%.6f'); pd.concat(ctl).to_csv(OUT/'Response_Controls.csv',index=False,float_format='%.6f')
checks=[]
for d in sorted(x for r in ('st','st2','st_w','st_slack') for x in glob.glob(str(H/r/'runs/X_*'))):
    d=Path(d); row=dict(stage=d.parent.parent.name,run=d.name,completed=ok(d))
    if ok(d):
        k=rd(d,'Kernel_ON_Annual').loc[2027:]; v=rd(d,'Volume_Measure_Annual'); c=rd(d,'Credit_Annual').loc[2027:]
        it=pd.read_csv(d/'Iterations.csv')
        if 'phase' in it: it=it[it.phase.isna()]
        t=it.groupby('year').tail(1)
        roll=k.capital_close-(k.capital_open-k.depreciation_real+k.formation_real-k.b10_damage+k.b10_repair)
        unexec=(1-k.capital_import_share)*col(k,'STRUCT_gov_unexecuted')/k.defl
        row.update(last_year=int(k.index.max()),accepted_residual_max=t.residual_vector.map(lambda s:max(map(abs,json.loads(s)))).max(),
            capital_roll_max=roll.abs().max(),capital_carry_max=(k.capital_open-k.capital_close.shift()).abs().max(),
            expenditure_identity_max=v.gdp_components_residual.abs().max(),sector_balance_sum_max=k[[x for x in k if x.startswith('NL_')]].sum(axis=1).abs().max(),
            output_minus_min_capacity_demand_max=(k.real_volume-np.minimum(k.capacity,k.desired_real-unexec)).abs().max(),
            executed_minus_approved_max=(c.executed_nfc-c.approved_nfc).max(),approved_minus_demand_max=(c.approved_nfc-c.demand_nfc).max(),
            years_at_capacity=int(((k.real_volume-k.capacity).abs()<1e-6).sum()),years=len(k))
    checks.append(row)
ch=pd.DataFrame(checks); ch.to_csv(OUT/'Checks.csv',index=False,float_format='%.6g')
print(ch.to_string(index=False))
rank=[]
for v,g in data.groupby('version'):
    for metric in ('real_gdp','market_consumption','firm_investment','capital_close'):
        x=g.pivot_table(index='year',columns='policy',values=metric,aggfunc='first').dropna()
        if x.shape[1]<3 or not len(x): continue
        for label,val in (('cum',x.sum()),('end',x.iloc[-1])):
            rank.append(dict(version=v,metric=metric,period=label,SQ=val.SQ,F=val.F,N3=val.N3,order=' > '.join(val.sort_values(ascending=False).index)))
pd.DataFrame(rank).to_csv(OUT/'Policy_Order.csv',index=False,float_format='%.3f')
# neutrality: new switches unset == Claude structural baseline; period: 30-year run == first 30 years of 50-year run
def same(a,b,last):
    out=[]
    for t in ('Kernel_ON_Annual','Volume_Measure_Annual','Credit_Annual','Government_Market','ROW_Funding','HH_Asset_Annual','Cash_Annual','External_Finance_Annual','Investment_Price_Annual'):
        x=pd.read_csv(a/f'{t}.csv'); y=pd.read_csv(b/f'{t}.csv'); x=x[x.year<=last].reset_index(drop=True); y=y[y.year<=last].reset_index(drop=True)
        cols=[c for c in y.columns if c in x.columns]
        # a column that exists in only one file (written when it is non-zero somewhere in the horizon) must be empty or zero here
        extra=[(z,c) for z,o in ((x,y),(y,x)) for c in z.columns if c not in o.columns]
        eq=len(x)==len(y) and all(z[c].fillna(0).eq(0).all() for z,c in extra) and all(x[c].equals(y[c]) if x[c].dtype==y[c].dtype else x[c].astype(float).equals(y[c].astype(float)) for c in cols)
        out.append(dict(table=t,rows=len(y),equal=bool(eq)))
    return out
per=[]
if ok(H/'st/runs/X_N_SQ'):
    per+=[dict(check='switches_unset_vs_claude_structural_SQ_to_2045',**r) for r in same(H/'st/runs/X_N_SQ',H6/'st/runs/X_INT_SQ',2045)]
for p in ('SQ','F','N3'):
    if ok(H/f'st/runs/X_H_{p}'):
        per+=[dict(check=f'30y_run_vs_50y_prefix_{p}',**r) for r in same(H/f'st/runs/X_H_{p}',H/f'st/runs/X_G_{p}',2056)]
if ok(H/'st2/runs/X_V2_SQ'):
    per+=[dict(check='corrected_diagnostic_patch_does_not_change_main_SQ_to_2055',**r) for r in same(H/'st2/runs/X_V2_SQ',H/'st/runs/X_G_SQ',2055)]
pe=pd.DataFrame(per); pe.to_csv(OUT/'Period_Check.csv',index=False); print(pe.groupby('check').equal.agg(['sum','count']).to_string())
