"""Annual tables, claim checks and the self-contained comparison page.  Reads run folders and the Work annual table only."""
import json
from pathlib import Path
import pandas as pd, numpy as np
H=Path('/home/claude/h5'); OUT=H/'d'; F=H/'src/chatgpt-v1-real-financial-growth-integration-20261230'
METRICS=[('nominal_gdp','名目GDP'),('real_gdp','実質GDP'),('household_income','家計可処分所得（発生・名目）'),('market_consumption','実質消費（市場）'),
 ('firm_investment','実質企業投資'),('capital_close','実質資本（期末）'),('capacity','生産能力'),('utilization_pct','稼働率（%）'),
 ('desired_over_capacity','希望需要／能力（倍）'),('credit_execution','企業の貸出実行（年間）'),('government_unpaid','政府未払（残高）'),('export_claim','輸出未収（残高）')]
KEYS=[k for k,_ in METRICS]
def from_run(d):
    d=H/d if not str(d).startswith('/') else Path(d)
    k=pd.read_csv(d/'Kernel_ON_Annual.csv').set_index('year'); v=pd.read_csv(d/'Volume_Measure_Annual.csv').set_index('year')
    c=pd.read_csv(d/'Credit_Annual.csv').set_index('year'); e=pd.read_csv(d/'External_Finance_Annual.csv').set_index('year')
    return pd.DataFrame({'nominal_gdp':k.gdp_nominal,'real_gdp':v.real_gdp_constant_price,'household_income':k.HH_disposable,
        'market_consumption':v.market_volume_constant_price,'firm_investment':k.get('capital_firm_real'),'capital_close':k.capital_close,'capacity':k.capacity,
        'utilization_pct':100*k.real_volume/k.capacity if 'real_volume' in k else np.nan,
        'desired_over_capacity':k.desired_real/k.capacity if 'desired_real' in k else np.nan,
        'credit_execution':c.executed_nfc,'government_unpaid':k.AP_GOV,'export_claim':e.closing_export_claim})
W=pd.read_csv(F/'Annual.csv')
def from_work(case,ext):
    g=W[W.case.isin([case,ext])].drop_duplicates(['year'],keep='first').sort_values('year').set_index('year')
    ren={'real_market_hh_consumption':'market_consumption','real_firm_formation':'firm_investment','real_capital_close':'capital_close',
         'real_capacity':'capacity','nfc_credit_execution':'credit_execution','export_claim_close':'export_claim'}
    g=g.rename(columns=ren)
    g['utilization_pct']=100*g.utilization; g['desired_over_capacity']=g.real_desired/g.capacity
    return g.reindex(columns=KEYS)
RUNS={'WORK':'rt_rc/runs/X_RC50_{p}','CLAUDE_PREV':'/home/claude/h4/s6/runs/X_ALLC_{p}','REVIEW_DS100':'rt_rev/runs/X_DS100_{p}',
      'SENS_NG':'rt_rev2/runs/X_NG_{p}','REVIEW_DS50':'rt_rev/runs/X_DS50_{p}','WORK_JOIN':'rt_join/runs/X_MC_JOIN_{p}','SENS_GATEONLY':'rt_rev2/runs/X_GATEONLY_{p}'}
data=[]
for p in ('SQ','F','N3'):
    data.append(from_work(f'V1_{p}',f'V1EXT_{p}').reset_index().assign(version='V1',policy=p))
    for name,path in RUNS.items():
        d=path.format(p=p)
        if (Path(d) if d.startswith('/') else H/d).joinpath('Credit_Annual.csv').exists():
            data.append(from_run(d).reset_index().assign(version=name,policy=p))
data=pd.concat(data)[['version','policy','year']+KEYS]
data.to_csv(OUT/'data/Annual.csv',index=False,float_format='%.6f')
ix=data.set_index(['version','policy','year']).apply(pd.to_numeric,errors='coerce')
diffs=[]
for a,b in (('WORK','V1'),('REVIEW_DS100','WORK'),('SENS_NG','WORK'),('REVIEW_DS50','WORK'),('WORK','CLAUDE_PREV')):
    diffs.append((ix.loc[a]-ix.loc[b]).dropna(how='all').reset_index().assign(comparison=f'{a}_minus_{b}'))
pd.concat(diffs).to_csv(OUT/'data/Annual_Differences.csv',index=False,float_format='%.6f')
# policy ordering under each specification
rank=[]
for v,g in data.groupby('version'):
    for metric in ('real_gdp','market_consumption','firm_investment'):
        g2=g[g.year>=2027].copy(); g2[metric]=pd.to_numeric(g2[metric],errors='coerce')
        cum=g2.groupby('policy')[metric].sum(min_count=1); last=g2[g2.year==g2.year.max()].set_index('policy')[metric]
        if len(cum.dropna())<3: continue
        rank.append(dict(version=v,metric=metric,cum_SQ=cum.SQ,cum_F=cum.F,cum_N3=cum.N3,cum_order=' > '.join(cum.sort_values(ascending=False).index),
                         end_year=int(g2.year.max()),end_SQ=last.SQ,end_F=last.F,end_N3=last.N3,end_order=' > '.join(last.sort_values(ascending=False).index)))
pd.DataFrame(rank).to_csv(OUT/'data/Policy_Order_Sensitivity.csv',index=False,float_format='%.3f')
resp=pd.read_csv(H/'out/Response_Annual.csv')
# ---- page
def series(vers):
    out={}
    for p in ('SQ','F','N3'):
        out[p]={}
        for v in vers:
            g=data[(data.policy==p)&(data.version==v)].set_index('year')
            if not len(g): continue
            out[p][v]={k:[None if (y not in g.index or pd.isna(g.at[y,k])) else round(float(g.at[y,k]),3) for y in range(2026,2076)] for k in KEYS}
    return out
mv=[('V1','旧V1'),('WORK','Work統合'),('CLAUDE_PREV','Claude前回'),('REVIEW_DS100','改善案（超過需要→投資）'),('SENS_NG','感度（収益掛け目なし）')]
s=pd.read_csv(H/'out/Structure_Annual.csv')
struct={}
for p in ('SQ','F','N3'):
    g=s[s.case==f'RC_{p}'].set_index('year')
    struct[p]={k:[None if y not in g.index else round(float(g.at[y,k]),2) for y in range(2026,2076)] for k in ('capacity','desired_real','gov_orders_protected','export_orders','firm_orders','hh_consumption_desired','hh_consumption','firm_expansion_orders')}
rt={}
for (st,sh),g in resp.groupby(['set','shock']):
    g=g.set_index('year')
    rt.setdefault(sh,{})[st]={k:[round(float(g.at[y,k]),3) for y in (2035,2036,2040,2045)] for k in ('real_gdp','market_consumption','firm_investment','capital_close','export_delivered','hh_saving_nominal')}
payload=json.dumps(dict(m=METRICS,mv=mv,main=series([v for v,_ in mv]),struct=struct,resp=rt),ensure_ascii=False,separators=(',',':'),allow_nan=False)
(OUT/'Comparison.html').write_text((H/'code/page.html').read_text().replace('__DATA__',payload))
print(pd.DataFrame(rank).to_string(index=False,float_format=lambda v:f'{v:.0f}'))
