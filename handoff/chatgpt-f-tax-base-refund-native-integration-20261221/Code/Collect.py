import json,re,sys
from pathlib import Path
import pandas as pd

runs,fixed,out=map(Path,sys.argv[1:4])
p=runs/'ON'
a=pd.read_csv(p/'Kernel_ON_Annual.csv')
t=pd.read_csv(p/'Policy_Tax.csv')
assert list(a.year)==list(range(2026,2026+len(a)))
assert list(t.year)==list(a.year[1:])
assert list(a.loc[0,['gdp_nominal','real_gdp']])==[600,580]
assert (a.real_gdp<=a.capacity+1e-8).all()
assert (t.medical_output_vat>=0).all()
assert (t.loc[t.year<2033,'medical_output_vat']==0).all()
u=pd.read_csv(p/'Tax_Sources.csv')
expected=t.identified_vat+t.remainder_held+t.medical_output_vat
actual=t.year.map(u[u.source.eq('consumption_tax')].groupby('year').accrued.sum())
assert (expected-actual).abs().max()<1e-7
assert (expected-t.cash-t.unpaid).abs().max()<1e-7
c=pd.read_csv(p/'Cash_Annual.csv').set_index('year')
j=pd.read_csv(p/'accounting_journal.csv')
j=j[(j.year>2026)&(j.sector!='SS')].copy()
j['residual']=[c.at[y,'dep_'+s]-c.at[y-1,'dep_'+s]-net-old-fin for y,s,net,old,fin in zip(j.year,j.sector,j.cash_net,j.repayment_net,j.financing_net)]
assert j.residual.abs().max()<1e-6
j.to_csv(out/'Cash_Check.csv',index=False)
x=pd.read_csv(p/'Trade_Invoices.csv')
assert x.invoice_id.is_unique
assert (x.order-x.cash-x.credit-x.undelivered).abs().max()<=1e-8
a=a[['year','real_gdp','gdp_nominal','capacity','HH_cash_resource','cash_delivery_household_consumption',
     'formation_real','gg_pb','gg_debt','AP_GOV','AP_SS','I_firm']]
a=a.merge(t,how='left',on='year')
a=a.merge(u.groupby(['year','source']).accrued.sum().unstack().add_suffix('_accrued'),how='left',on='year')
a=a.merge(pd.read_csv(p/'enterprise_profit.csv').groupby('year').entrepreneurial_profit.sum(),how='left',on='year')
for f,cols in [('Government_Market',['settled','unraised']),('Credit_Annual',['reserves_close','executed_total']),('BOJ_Annual',['confirmed_reserves'])]:
    a=a.merge(pd.read_csv(p/(f+'.csv'))[['year',*cols]],how='left',on='year')
a['reserve_proxy_minus_boj']=a.reserves_close-a.confirmed_reserves
old=pd.read_csv(fixed/'Annual.csv')
sq=old[old.series.eq('SQ')].set_index('year')
f=old[old.series.eq('F')].set_index('year')
a['real_gdp_minus_SQ']=a.real_gdp-a.year.map(sq.real_gdp)
a['cumulative_real_gdp_minus_SQ']=a.real_gdp_minus_SQ.cumsum()
a['real_gdp_minus_F_fixed']=a.real_gdp-a.year.map(f.real_gdp)
a['cumulative_real_gdp_minus_F_fixed']=a.real_gdp_minus_F_fixed.cumsum()
a['F_prior_cash_pool_diagnostic']=(a.year.sub(1).map(t.set_index('year').cash)-a.year.sub(1).map(sq.cash)).clip(lower=0).where(a.year>=2036)
a['vat_credit_executed']=0.
a['tax_refund_executed']=0.
a['middle_quintile_rebate_executed']=0.
a['additional_debt_repayment_executed']=0.
a.insert(0,'series','F 医療課税診断')
all_rows=pd.concat([old,a],ignore_index=True)
all_rows.to_csv(out/'Annual.csv',index=False)
t.to_csv(out/'Medical_Tax.csv',index=False)
u.to_csv(out/'Tax_Sources.csv',index=False)
html=(fixed/'Comparison_Standalone.html').read_text()
payload=all_rows.to_json(orient='records',double_precision=15)
html,n=re.subn(r'const data=.*?;\n',lambda _:'const data='+payload+';\n',html,count=1)
assert n==1
html=html.replace('2026–2055年、C−0.5%平時、C1。','2026–2055年、C−0.5%平時、C1。F 医療課税診断は国内の保険医療現金購入に限定。仕入控除や損税の資格・帰属、既存残余との重複は未同定。')
(out/'Comparison_Standalone.html').write_text(html)
from math import isclose
for jrow,crow in zip(json.loads(payload),pd.read_csv(out/'Annual.csv').to_dict('records'),strict=True):
    for k,v in jrow.items():
        z=crow[k]
        assert (v is None and pd.isna(z)) or v==z or (isinstance(v,(int,float)) and isclose(v,z,rel_tol=1e-12,abs_tol=1e-12))
print('Annual rows',len(all_rows),'cash maximum',j.residual.abs().max())
for left,right in [('ON','REPEAT'),('OFF',None)]:
    l=runs/left
    rr=(runs/right) if right else runs.parent.parent/'tax/runs/F'
    names=sorted(a.name for a in l.glob('*.csv') if (rr/a.name).is_file() and a.name!='Policy_Tax.csv')
    same=[n for n in names if (l/n).read_bytes()==(rr/n).read_bytes()]
    print(left,right,'byte checks',len(same),len(names))
