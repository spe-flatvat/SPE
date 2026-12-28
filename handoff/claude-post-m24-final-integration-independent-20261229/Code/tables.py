import pandas as pd,numpy as np,csv,hashlib,os
from pathlib import Path
O=Path('out'); d=Path('r/handoff/chatgpt-post-m24-final-integration-20261229'); md=Path('r/handoff/claude-m24at-final-credit-closure-20261227')
h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
# custody of the fixed delivery
m={r['path']:r for r in csv.DictReader(open(d/'Manifest.csv'))}; rs={r['path']:r for r in csv.DictReader(open(d/'Raw_Source_Manifest.csv'))}
rows=[]
for p in sorted(x for x in d.rglob('*') if x.is_file()):
    k=str(p.relative_to(d)); size=p.stat().st_size; sha=h(p)
    ref=m.get(k) or rs.get(k)
    rows.append(dict(path=k,bytes=size,sha256=sha,reference='Manifest' if k in m else 'Raw_Source_Manifest' if k in rs else 'NONE',
        result='NOT_LISTED' if ref is None else ('MATCH' if int(ref['bytes'])==size and ref['sha256']==sha else 'MISMATCH')))
pd.DataFrame(rows).to_csv(O/'Fixed_Delivery_Custody.csv',index=False)
# byte and numeric comparison of the re-runs
byte=[];num=[]
for run in sorted(Path('root/runs').glob('X_*')):
    t=run.name[2:]
    if t.startswith('AB50'): continue
    ref={k.split('/')[2]:v['sha256'] for k,v in rs.items() if k.split('/')[1]==t} if t.startswith('FINAL') else {p.name:h(p) for p in (md/'Raw'/t[4:]).glob('*.csv')}
    mine={p.name:h(p) for p in run.glob('*.csv')}
    for f in sorted(set(ref)|set(mine)):
        byte.append(dict(case=t,file=f,result='IDENTICAL' if ref.get(f)==mine.get(f) else 'ONLY_ONE_SIDE' if f not in ref or f not in mine else 'DIFFERENT'))
    if t.startswith('FINAL'):
        a=pd.read_csv(run/'Kernel_ON_Annual.csv',float_precision='round_trip');b=pd.read_csv(d/'Raw'/t/'Kernel_ON_Annual.csv',float_precision='round_trip')
        c=[k for k in a.columns if pd.api.types.is_numeric_dtype(a[k]) and k!='year'];e=(a[c]-b[c]).abs();nz=e.gt(0).any(axis=1);i=nz.idxmax() if nz.any() else None
        num.append(dict(comparison='rerun vs fixed delivery',case=t,first_year_differing=None if i is None else int(a.year[i]),size_first=None if i is None else float(e.iloc[i].max()),max_abs=float(np.nanmax(e.values)),real_gdp_max_abs=float(e.real_gdp.max())))
for c in ('SQ','F','N3'):
    a=pd.read_csv(f'env/mine/ABC_{c}.csv',float_precision='round_trip');b=pd.read_csv(f'env/pub/ABC_{c}.csv',float_precision='round_trip')
    k=[x for x in a.columns if pd.api.types.is_numeric_dtype(a[x]) and x!='year'];e=(a[k]-b[k]).abs();nz=e.gt(0).any(axis=1);i=nz.idxmax()
    num.append(dict(comparison='environment control: identical code, 3.13 vs public 3.12.16',case='ABC_GM_CP_P_'+c,first_year_differing=int(a.year[i]),size_first=float(e.iloc[i].max()),max_abs=float(np.nanmax(e.values)),real_gdp_max_abs=float(e.real_gdp.max())))
pd.DataFrame(byte).to_csv(O/'Rerun_Byte_Comparison.csv',index=False);pd.DataFrame(num).to_csv(O/'Rerun_Numeric_Comparison.csv',index=False)
print(pd.DataFrame(byte).groupby(['case','result']).size().unstack(fill_value=0))
# effect of the lending facility, same-environment control
rd=lambda t,n:pd.read_csv(f'root/runs/X_{t}/{n}.csv',low_memory=False).set_index('year')
iso=[];ann=[]
for p in ('SQ','F','N3'):
    for arm in ('AB50','FINAL50'):
        t=f'{arm}_GM_CP_P_{p}';c=rd(t,'Credit_Annual').loc[2027:2055];g=rd(t,'Government_Market').loc[2027:2055];k=rd(t,'Kernel_ON_Annual').loc[2027:2055];v=rd(t,'Volume_Measure_Annual').loc[2027:2055]
        x=pd.DataFrame(dict(case=f'GM_CP_P_{p}',arm=arm,real_gdp=v.real_gdp_constant_price,capacity=k.capacity,consumption=v.market_volume_constant_price,unmet_consumption_nominal=v.unmet_nominal,
            firm_investment=k.capital_firm_real,credit_demand=c.demand_hh+c.demand_nfc,credit_approved=c.approved_total,cb_draw=c.cb_draw if 'cb_draw' in c else 0.,bank_gov_purchase=g.fin_actual,
            bank_equity_close=c.equity_close,capital_ratio=c.capital_ratio,signed_capital_at_screen=c.signed_capital_at_screen,signed_liquidity_at_screen=c.signed_liquidity_at_screen,government_debt=k.gg_debt,government_unpaid=k.AP_GOV))
        ann.append(x.reset_index())
ann=pd.concat(ann);ann.to_csv(O/'Lending_Isolation_Annual.csv',index=False)
for (case,arm),g in ann.groupby(['case','arm']):
    g=g.set_index('year')
    iso.append(dict(case=case,arm=arm,gdp_2055=g.real_gdp[2055],gdp_sum_2027_2055=g.real_gdp.sum(),consumption_sum=g.consumption.sum(),investment_sum=g.firm_investment.sum(),credit_sum=g.credit_approved.sum(),cb_draw_sum=g.cb_draw.sum(),bank_gov_purchase_sum=g.bank_gov_purchase.sum(),debt_plus_unpaid_2055=g.government_debt[2055]+g.government_unpaid[2055],bank_equity_2055=g.bank_equity_close[2055],credit_2055=g.credit_approved[2055]))
i=pd.DataFrame(iso).set_index(['case','arm']);diff=(i.xs('FINAL50',level='arm')-i.xs('AB50',level='arm')).assign(arm='FINAL50_minus_AB50').set_index('arm',append=True)
pd.concat([i,diff]).sort_index().to_csv(O/'Lending_Isolation.csv');print(diff.round(2).T)
# late-horizon capital and credit
a=pd.read_csv(d/'Annual_Comparison.csv');rows=[]
for (arm,case),g in a.groupby(['arm','case']):
    g=g.set_index('year');z=g.index[(g.index>=2040)&(g.bank_credit<1e-9)]
    rows.append(dict(arm=arm,case=case,bank_equity_2045=g.bank_equity[2045],bank_equity_2055=g.bank_equity[2055],credit_2053=g.bank_credit[2053],credit_2054=g.bank_credit[2054],credit_2055=g.bank_credit[2055],investment_2055=g.firm_formation[2055],gdp_2053=g.gdp[2053],gdp_2055=g.gdp[2055],cb_draw_years=int((g.cb_draw.fillna(0)>1e-9).sum()),cb_draw_sum=g.cb_draw.fillna(0).sum(),years_with_draw_and_bank_gov_purchase=int(((g.cb_draw.fillna(0)>1e-9)&(g.bank_bond_purchase>1e-9)).sum())))
pd.DataFrame(rows).to_csv(O/'Late_Horizon_Bank_Scan.csv',index=False)
# meaning of the 50 / 100 share
rows=[]
for t in sorted(x.name[2:] for x in Path('root/runs').glob('X_FINAL*')):
    F=rd(t,'ROW_Funding');F=F[F.fa_limit.notna()];H=rd(t,'HH_Asset_Annual')
    want=np.maximum(pd.concat([F.hh_demand_prior,F.hh_free,F.fa_limit],axis=1).min(axis=1),F.hh_quota_bid)
    rows.append(dict(case=t,household_prior_demand=F.hh_demand_prior.sum(),quota_bid=F.hh_quota_bid.sum(),bid_if_full=want.sum(),bid=F.hh_bid.sum(),bid_over_full=F.hh_bid.sum()/want.sum(),household_issue=F.hh_issue.sum(),total_issue=F.issue.sum(),total_limit=F.fa_limit.sum(),household_module_foreign_executed=H.foreign_executed.loc[2027:].sum()))
pd.DataFrame(rows).to_csv(O/'External_Bid_Share.csv',index=False)
rows=[]
for t in sorted(x.name[2:] for x in Path('root/runs').glob('X_FINAL*')):
    E=pd.read_csv(f'root/runs/X_{t}/enterprise_profit.csv').query("sector=='NFC'").set_index('year').loc[2027:2055];df=E.dividend_declared-E.dividend_proxy
    rows.append(dict(case=t,years_below_envelope=int((df<-1e-9).sum()),years_above=int((df>1e-9).sum()),sum_declared_minus_envelope=df.sum(),declared_sum=E.dividend_declared.sum(),paid_sum=E.explicit_dividend_paid.sum(),arrears_2055=E.explicit_dividend_close.iloc[-1]))
pd.DataFrame(rows).to_csv(O/'Dividend_Settlement.csv',index=False);print(pd.DataFrame(rows).round(2).to_string(index=False))
