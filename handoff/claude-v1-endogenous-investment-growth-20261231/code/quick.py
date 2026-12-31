import sys,pandas as pd,numpy as np
for d in sys.argv[1:]:
    try:
        k=pd.read_csv(d+'/Kernel_ON_Annual.csv').set_index('year'); v=pd.read_csv(d+'/Volume_Measure_Annual.csv').set_index('year'); e=pd.read_csv(d+'/External_Finance_Annual.csv').set_index('year')
        c=pd.read_csv(d+'/Credit_Annual.csv').set_index('year')
    except Exception: print(d,'missing'); continue
    ys=[y for y in (2027,2035,2045,2056,2065,2075) if y in k.index]; x=k.loc[ys]
    t=pd.DataFrame({'Y':v.real_gdp_constant_price.reindex(ys),'u':x.real_volume/x.capacity,'d/c':x.desired_real/x.capacity,'C':v.market_volume_constant_price.reindex(ys),
      'If':x.capital_firm_real,'K':x.capital_close,'rel':x.get('GROW_relative_price'),'m':x.capital_import_share,'X':x.X/x.defl,'M':x.M/x.defl,'P':x.defl,'os':(x.os_nfc+x.os_fin)/x.gdp_nominal,
      'claim':e.closing_export_claim.reindex(ys),'G':(x.G_cash+x.I_gg)/x.defl,'exec':c.executed_nfc.reindex(ys),'incK':x.get('research_incremental_target_capital'),'ret':x.get('research_return_factor')})
    u=(k.loc[2027:].real_volume<k.loc[2027:].capacity-1e-6).sum()
    print(d.split('/')[-1],'last',k.index.max(),'years below capacity',int(u)); print(t.T.to_string(float_format=lambda z:f'{z:.3f}'))
