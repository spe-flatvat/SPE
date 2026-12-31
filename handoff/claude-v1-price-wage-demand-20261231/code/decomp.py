"""Demand orders relative to capacity (gross of import content), by component."""
from pathlib import Path
import pandas as pd
H=Path('/home/claude/h9'); H8=Path('/home/claude/h8')
def col(k,n): return k[n].fillna(0.0) if n in k else 0.0*k.defl
def decomp(d):
    k=pd.read_csv(Path(d)/'Kernel_ON_Annual.csv').set_index('year').loc[2027:]; P=k.defl; cap=k.capacity
    x=pd.DataFrame({'government':(k.G_cash+k.I_gg+col(k,'STRUCT_gov_unexecuted'))/P/cap,'own_account':k.G_noncash_cfc/P/cap,'exports':k.EX_order_nominal/P/cap,
        'consumption':k.HH_C_financed/P/cap,'housing':k.HH_I_financed/P/cap,'firm_investment':(k.F_fin_repl+k.F_fin_exp)/P/cap,
        'npish':(k.C_npish+k.I_npish)/P/cap,'import_share':col(k,'capital_import_share'),'desired_over_capacity':(k.desired_volume-(1-col(k,'capital_import_share'))*col(k,'STRUCT_gov_unexecuted')/P)/cap,
        'capacity':cap,'government_real':(k.G_cash+k.I_gg+col(k,'STRUCT_gov_unexecuted'))/P,'consumption_real':k.HH_C_financed/P})
    x['gross_sum']=x[['government','own_account','exports','consumption','housing','firm_investment','npish']].sum(axis=1)
    return x
CASES={('GROWTH','SQ'):H8/'st/runs/X_G_SQ',('PW','SQ'):H/'st/runs/X_P_PW_SQ',('PWR','SQ'):H/'st/runs/X_P_PWR_SQ',('A_ANCHOR','SQ'):H/'st_b/runs/X_A_ANCHOR_SQ',('A_ANCHOR_PWR','SQ'):H/'st_b/runs/X_A_ANCHOR_PWR_SQ',
       ('S_STRONG','SQ'):H/'st/runs/X_S_STRONG_SQ',('PWR','F'):H/'st/runs/X_P_PWR_F',('PWR','N3'):H/'st/runs/X_P_PWR_N3',('GROWTH','N3'):H8/'st/runs/X_G_N3'}
out=[decomp(d).reset_index().assign(version=v,policy=p) for (v,p),d in CASES.items()]
pd.concat(out).to_csv(H/'out/Demand_Decomposition.csv',index=False,float_format='%.6f')
if __name__=='__main__':
    t=pd.concat(out); t=t[t.year.isin([2027,2045,2075])].drop(columns=['capacity','government_real','consumption_real'])
    print(t[t.policy=='SQ'].set_index(['version','year']).drop(columns='policy').to_string(float_format=lambda v:f'{v:.3f}'))
