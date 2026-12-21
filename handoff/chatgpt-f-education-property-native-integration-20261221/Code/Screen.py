"""Screen executed native purchases for independently identifiable new VAT."""
import json
import re
import sys
from pathlib import Path

import pandas as pd
from edu_re_base import new_base, sector_year, staged_increment, tx_class

runs,fixed,out=map(Path,sys.argv[1:4])
d=pd.read_csv(runs/'ledger.csv')
a=pd.read_csv(runs/'Kernel_ON_Annual.csv')
assert list(a.year)==list(range(2026,2056))
assert tuple(a.loc[0,['gdp_nominal','real_gdp']])==(600,580)
assert (a.real_gdp<=a.capacity+1e-8).all()
c=pd.read_csv(runs/'Cash_Annual.csv').set_index('year')
j=pd.read_csv(runs/'accounting_journal.csv')
j=j[(j.year>2026)&(j.sector!='SS')].copy()
j['residual']=[c.at[y,'dep_'+s]-c.at[y-1,'dep_'+s]-net-old-fin
               for y,s,net,old,fin in zip(j.year,j.sector,j.cash_net,j.repayment_net,j.financing_net)]
assert j.residual.abs().max()<1e-6
j.to_csv(out/'Cash_Recheck.csv',index=False)
expected={'EDU_TUITION','EDU_JUKU','RES_RENT','LAND_LEASE','LAND_TRANSFER','BLDG_NEW','BLDG_TRANSFER_USED','BIZ_RENT'}
# Current native schema has no direct postings for these legal transaction classes.
# Failing here on a new invoice label forces review of the binding before any use.
assert not d.item.isin(expected).any()
hh=d.loc[d.payer.eq('HH') & d.item.isin([
    'consumption_incl_vat','consumption_incl_vat_import_content','patient_charge_within_consumption'])]
hh=hh.groupby('year')[['accrued','paid']].sum().add_prefix('HH_aggregate_')
rent=d.loc[d.item.eq('government_land_rent_unidentified_payer')].groupby('year')[['accrued','paid']].sum().add_prefix('government_unidentified_land_rent_')
scope=a[['year']].merge(hh,how='left',on='year').merge(rent,how='left',on='year')
if 'owner_service' in a:
    scope['imputed_owner_service']=a.owner_service
scope.to_csv(out/'Native_30Y_Identification.csv',index=False)
d.groupby(['payer','payee','item'],as_index=False).agg(rows=('year','size'),first=('year','min'),
    last=('year','max'),accrued=('accrued','sum'),cash=('paid','sum')).to_csv(out/'Native_Posting_Inventory.csv',index=False)
rows=[]
for year in a.year:
    for kind in sorted(expected|{'IMPUTED_RENT','EDU_PUBLIC_NONMARKET','EDU_SUBSIDY','FIN'}):
        current,policy=tx_class(kind)
        unknown=policy=='NEW_BASE'
        amount=new_base(None,None,None,None)
        result=sector_year(amount,.05,0.,None,0.,0.,None) if unknown else {}
        rows.append(dict(year=year,kind=kind,current=current,policy=policy,
                         eligible_new_base=amount,assessment=result.get('status',policy),
                         incremental_tax_assessed=result.get('sales_tax'),input_credit=result.get('credit'),
                         posted_increment=0.))
pd.DataFrame(rows).to_csv(out/'Eligibility_Annual.csv',index=False)
assert staged_increment(None,2035,'EDU',None) is None
# Publish only previously solved series. Preserve the exact fixed CSV bytes.
raw=(fixed/'Annual.csv').read_bytes()
(out/'Annual.csv').write_bytes(raw)
source=(fixed/'Comparison_Standalone.html').read_text()
values=json.loads(re.search(r'const data=(.*?);\n',source).group(1))
tab=pd.read_csv(out/'Annual.csv')
assert len(values)==len(tab)==180
from math import isclose
for row, ref in zip(values,tab.to_dict('records'),strict=True):
    for k,v in row.items():
        z=ref[k]
        assert (v is None and pd.isna(z)) or v==z or (isinstance(v,(float,int)) and isclose(v,z,rel_tol=1e-12,abs_tol=1e-12)), (k,v,z)
(out/'Comparison_Standalone.html').write_text(source.replace('<h1>SPE 限定政策比較</h1>',
    '<h1>SPE 限定政策比較</h1><p>教育・住宅賃貸・土地・不動産は既存VATとの重複を排除できる請求書を識別できず、追加系列は保留。掲載データは前回固定の6系列。</p>'))
print('Native screening years',len(a),'cash residual',j.residual.abs().max(),'HTML rows',len(values))
