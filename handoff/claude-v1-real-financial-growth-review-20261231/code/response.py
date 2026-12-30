"""Paired one-off shock responses (2035, +1 trillion): shock minus its own control.  -> out/Response_Annual.csv"""
from pathlib import Path
import pandas as pd
H=Path('/home/claude/h5')
SETS={'CURRENT':('rt_rev/runs/X_R_CTL_SQ','rt_rev/runs/X_R_ORD_SQ','rt_rev/runs/X_R_INC_SQ'),
      'DS50':('rt_rev/runs/X_R_DSCTL_SQ','rt_rev/runs/X_R_DSORD_SQ','rt_rev/runs/X_R_DSINC_SQ'),
      'SLACK_DIAG':('rt_rev/runs/X_R_SLCTL_SQ','rt_rev/runs/X_R_SLORD_SQ','rt_rev/runs/X_R_SLINC_SQ'),
      'NG_DIAG':('rt_rev2/runs/X_NGCTL_SQ','rt_rev2/runs/X_NGORD_SQ','rt_rev2/runs/X_NGINC_SQ')}
def load(d):
    d=H/d
    if not (d/'Volume_Measure_Annual.csv').exists() or not (d/'Kernel_ON_Annual.csv').exists(): return None
    k=pd.read_csv(d/'Kernel_ON_Annual.csv').set_index('year'); v=pd.read_csv(d/'Volume_Measure_Annual.csv').set_index('year')
    c=pd.read_csv(d/'Credit_Annual.csv').set_index('year')
    P=k.defl
    return pd.DataFrame({'real_gdp':v.real_gdp_constant_price,'real_volume':k.real_volume,'capacity':k.capacity,'utilization':k.real_volume/k.capacity,
        'market_consumption':v.market_volume_constant_price,'hh_consumption_model':k.HH_consumption/P,'formation_real':k.formation_real,
        'firm_investment':k.capital_firm_real,'capital_close':k.capital_close,'private_scale':k.RAT_scale,'export_delivered':k.X/P,
        'gov_orders':(k.G_cash+k.G_noncash_cfc+k.I_gg)/P,'household_income_nominal':k.HH_disposable,'hh_saving_nominal':k.HH_saving,
        'hh_deposits_nominal':k.DEP_HH,'price':k.defl,'credit_execution':c.executed_nfc,'government_debt':k.gg_debt}).loc[2027:]
rows=[]; levels=[]
for name,(ctl,order,inc) in SETS.items():
    base=load(ctl)
    if base is None: continue
    levels.append(base.reset_index().assign(set=name,case='CONTROL'))
    for shock,path in (('GOV_INVEST_+1',order),('HH_BENEFIT_+1',inc)):
        x=load(path)
        if x is None: continue
        d=(x-base).loc[2034:]
        rows.append(d.reset_index().assign(set=name,shock=shock))
r=pd.concat(rows); r.to_csv(H/'out/Response_Annual.csv',index=False,float_format='%.6f')
pd.concat(levels).to_csv(H/'out/Response_Controls.csv',index=False,float_format='%.6f')
show=r[r.year.isin([2035,2036,2040,2045])]
cols=['real_gdp','market_consumption','formation_real','firm_investment','export_delivered','capital_close','capacity','hh_saving_nominal','household_income_nominal','utilization']
for (s,sh),g in show.groupby(['set','shock'],sort=False):
    print(s,sh); print(g.set_index('year')[cols].T.to_string(float_format=lambda v:f'{v:+.3f}'))
for l in levels:
    n=l.set.iloc[0]; g=l.set_index('year'); print('CONTROL',n, {y:(round(g.utilization[y],3),round(g.real_gdp[y],1),round(g.private_scale[y],3)) for y in (2027,2035,2045)})
