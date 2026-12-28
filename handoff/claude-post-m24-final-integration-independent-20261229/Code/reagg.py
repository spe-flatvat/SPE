import pandas as pd,numpy as np,csv
from pathlib import Path
d=Path('r/handoff/chatgpt-post-m24-final-integration-20261229'); md=Path('r/handoff/claude-m24at-final-credit-closure-20261227/Raw')
a=pd.read_csv(d/'Annual_Comparison.csv'); Y=range(2027,2056)
checks=[]
def chk(name,n,bad,mx): checks.append(dict(check=name,rows=n,failures=bad,max_value=mx))
# 1) delivered annual table against the fixed kernel CSVs (30 candidate, 24 B0)
pairs={'capacity':'capacity','government_debt':'gg_debt','government_unpaid':'AP_GOV','firm_formation':'capital_firm_real'}
for arm,dirs in (('FINAL',[(p.name.split('_',1),p) for p in sorted((d/'Raw').iterdir())]),('B0',[(('B0',c),md/c) for c in sorted(set(a[a.arm=='B0'].case))])):
    res={k:[] for k in pairs}; cap=[]
    for (ar,case),p in dirs:
        k=pd.read_csv(p/'Kernel_ON_Annual.csv',low_memory=False).set_index('year').loc[list(Y)]
        g=a[(a.arm==ar)&(a.case==case)].set_index('year').loc[list(Y)]
        for col,kc in pairs.items(): res[col].append((g[col]-k[kc]).abs().max())
        cap.append((g.gdp-k.capacity).max())
    for col,v in res.items(): chk(f'{arm}: annual table {col} = kernel',len(v),int(sum(x>1e-6 for x in v)),float(max(v)))
    chk(f'{arm}: real GDP <= capacity',len(cap),int(sum(x>1e-6 for x in cap)),float(max(cap)))
# 2) case summary recomputed
cs=pd.read_csv(d/'Case_Summary.csv').set_index(['arm','case'])
err=[];err2=[]
for (arm,case),g in a.groupby(['arm','case']):
    g=g.set_index('year'); r=cs.loc[(arm,case)]
    for col,val in (('gdp_2055',g.gdp[2055]),('market_volume_sum_2027_2055',g.market_volume.sum()),('domestic_credit_sum',g.bank_credit.sum()),('bank_government_purchase_sum',g.bank_bond_purchase.sum()),('export_claim_2055',g.export_claim[2055]),('government_debt_2055',g.government_debt[2055]),('government_unpaid_2055',g.government_unpaid[2055]),('bank_equity_min',g.bank_equity.min())):
        err.append(abs(r[col]-val))
chk('case summary = annual table',len(err),int(sum(x>1e-6 for x in err)),float(max(err)))
ca=pd.read_csv(d/'Candidate_Annual_30Y.csv')
m=a.merge(ca,on=['arm','case','year'],suffixes=('','_c')); e=(m.gdp-m.gdp_c).abs()
chk('30-year candidate table = annual table (GDP)',len(e),int((e>1e-6).sum()),float(e.max()))
# 3) F ledger
f=a[a.case.str.endswith('_F')]
for name,v in (('F planned halves equal',(f.f_planned_rebate-f.f_planned_repayment).abs()),('F paid <= free cash',(f.f_rebate_cash_paid+f.f_repayment_paid-f.f_free_cash)),('F free cash is zero',f.f_free_cash),('F extra redemption zero',f.debt_extra_redemption)):
    chk(name,len(v),int((v>1e-6).sum()),float(v.max()))
e=[]
for _,g in f.groupby(['arm','case']):
    g=g.sort_values('year'); e.append((g.f_deferred_balance.diff().fillna(g.f_deferred_balance.iloc[0])-(g.f_planned_rebate+g.f_planned_repayment-g.f_rebate_cash_paid-g.f_repayment_paid)).abs().max())
chk('F deferred balance rolls forward',len(e),int(sum(x>1e-6 for x in e)),float(max(e)))
pd.DataFrame(checks).to_csv('ver/Reaggregation_Checks.csv',index=False); print(pd.DataFrame(checks).to_string(index=False))
# 4) comparison table
def case_row(arm,case):
    g=a[(a.arm==arm)&(a.case==case)].set_index('year')
    k=pd.read_csv((md/case if arm=='B0' else d/'Raw'/f'{arm}_{case}')/'Kernel_ON_Annual.csv',low_memory=False).set_index('year')
    dis=g.gdp.pct_change()*100
    return dict(arm=arm,case=case,gdp_2055=g.gdp[2055],gdp_cum=g.gdp.sum(),gdp_2050=g.gdp[2050],consumption_cum=g.market_volume.sum(),household_accrual_income_cum=g.household_accrual_income.sum(),household_cash_receipts_cum=g.household_cash_receipts.sum(),
        firm_investment_cum=g.firm_formation.sum(),export_claim_2055=g.export_claim[2055],debt_2055=g.government_debt[2055],unpaid_2055=g.government_unpaid[2055],bank_equity_2055=g.bank_equity[2055],bank_equity_min=g.bank_equity.min(),
        credit_2055=g.bank_credit[2055],investment_2055=g.firm_formation[2055],credit_cum=g.bank_credit.sum(),cb_draw_cum=g.cb_draw.fillna(0).sum(),bank_gov_buy_cum=g.bank_bond_purchase.sum(),
        years_draw_and_gov_buy=int(((g.cb_draw.fillna(0)>1e-9)&(g.bank_bond_purchase>1e-9)).sum()),irr_indicator_max=g.irr_indicator.max(),worst_gdp_change_2040on_pct=dis.loc[2040:].min())
rows=[case_row(arm,case) for arm,case in sorted(set(zip(a.arm,a.case))) if arm!='GovernmentSensitivity']
r=pd.DataFrame(rows); r.to_csv('ver/Comparison_Cases.csv',index=False)
base=r[r.arm=='B0'].set_index('case'); 
for arm in ('FINAL50','FINAL100'):
    x=r[r.arm==arm].set_index('case'); b=base.loc[x.index]
    print(arm,len(x),'cases')
    for col in ('gdp_2055','gdp_cum','consumption_cum','household_accrual_income_cum','household_cash_receipts_cum','firm_investment_cum','export_claim_2055','bank_equity_2055'):
        dlt=x[col]-b[col]; print('  %-28s mean %.1f min %.1f max %.1f n_lower %d'%(col,dlt.mean(),dlt.min(),dlt.max(),int((dlt<-1e-6).sum())))
    dlt=(x.debt_2055+x.unpaid_2055)-(b.debt_2055+b.unpaid_2055); print('  debt+unpaid mean %.1f min %.1f max %.1f'%(dlt.mean(),dlt.min(),dlt.max()))
# policy gaps
for arm in ('B0','FINAL50','FINAL100'):
    x=r[r.arm==arm].set_index('case')
    for sc in ('GM_CP','GM_PZ'):
        s=x.loc[sc+'_P_SQ']
        for p in ('F','N3'):
            y=x.loc[sc+'_P_'+p]; print(arm,sc,p,'-SQ gdp55 %.1f cum %.0f cons %.0f'%(y.gdp_2055-s.gdp_2055,y.gdp_cum-s.gdp_cum,y.consumption_cum-s.consumption_cum))
x=r[r.arm=='FINAL50'].set_index('case');b=base
for p in ('F','N3'):
    for col in ('gdp_2055','gdp_cum'):
        gb=[b.loc[c[:-len(p)-1]+'_SQ'][col] for c in []]
    sc=sorted({c.rsplit('_',1)[0] for c in x.index})
    for col in ('gdp_2055','gdp_cum'):
        g0=np.array([b.loc[s+'_'+p][col]-b.loc[s+'_SQ'][col] for s in sc]); g1=np.array([x.loc[s+'_'+p][col]-x.loc[s+'_SQ'][col] for s in sc])
        print(p,'-SQ',col,'B0 mean %.1f FINAL50 mean %.1f sign flips %d'%(g0.mean(),g1.mean(),int(((g0*g1<0)&(np.abs(g0)>.05)&(np.abs(g1)>.05)).sum())))
print(r[r.case.str.startswith('GM_CP')][['arm','case','gdp_2055','gdp_cum','consumption_cum','export_claim_2055','debt_2055','unpaid_2055','credit_2055','investment_2055','bank_equity_2055']].round(1).to_string(index=False))
print('draw&govbuy overlap years total',int(r.years_draw_and_gov_buy.sum()))
