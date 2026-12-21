import math
from f_base import medical_year,RefundLedger,compensation_overlap,payer_split,education_base,consumption_addition,f_pool
from tax_policy import TaxLedger
# Hand-calculated: cash base 105, first-year share 1/3, input base 42.
x=medical_year(105,.05,1/3,.4,0.,0.,0.,"KEEP")
for k,v in dict(sales_tax=5/3,embedded=2.,credit=2/3,payable=1.,nondeductible=4/3).items():
    assert math.isclose(x[k],v)
assert abs(x['gov_net']+x['inst_net']+x['payer_net'])<1e-12
t=TaxLedger().accrue('med','MED',105,63,42,.05)
assert t['accrued']==5 and t['cash_remit']==3 and t['unpaid']==2
r=RefundLedger(); r.claim('A',4);assert r.pay('A',1)==1 and r.outstanding('A')==3
try:r.claim('A',4)
except ValueError:pass
else:raise AssertionError('double claim')
assert compensation_overlap(2,3,'KEEP')['overlap']==2
assert payer_split(4,.5,{'insurance':.75,'patient':.25})=={'insurance':1.5,'patient':.5,'institution':2.}
assert education_base(None,1,99) is None and consumption_addition('LAND_TRANSFER',100)==0
assert f_pool(-2,1)==0 and f_pool(-1,3)==2
print('Medical net tax, credit vs cash, unpaid refund, duplicate, compensation overlap, pass-through, asset exclusion and finite pool PASS')
