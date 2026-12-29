"""Annual comparison tables: old formal / Work integrated / this research.  Reads run folders; no model code is run."""
import sys, json
from pathlib import Path
H=Path('/home/claude/h4'); W=H/'n/handoff/chatgpt-v1-common-circulation-integration-20261229'
sys.path.insert(0,str(W/'Code'))
import pandas as pd
from Results import enrich
OUT=H/'deliver'
METRICS=[('nominal_gdp','名目GDP'),('real_gdp','実質GDP'),('household_income','家計可処分所得（発生）'),
 ('real_market_hh_consumption','実質消費'),('real_firm_formation','実質企業投資'),('export_claim_close','輸出未収'),
 ('government_unpaid','政府未払'),('nfc_loan_arrears','企業延滞'),('bank_equity','銀行資本'),
 ('bank_screen_liquidity_signed','銀行の流動性余力（審査時）'),('bank_div_payable','銀行配当未払'),
 ('nfc_credit_demand','企業の信用需要'),('nfc_credit_approval','企業への信用承認')]
EXTRA=['nfc_cash_operating','nfc_deposit','nfc_borrower_room','nfc_entrepreneurial_profit','nfc_dividend_declared','nfc_principal_cash',
 'row_hh_order','row_fin_order','government_market_issued','government_debt','research_writeoff_nfc','fx_converted','fx_converted_exports','fx_face']
KEYS=[k for k,_ in METRICS]+EXTRA
RUNS={'WORK':'cr/runs/X_JOIN50_{p}','NEW':'crx2/runs/X_ALL75_{p}','FX_ONLY':'crx/runs/X_FX75_{p}',
      'RECOVERY_ONLY':'crx2/runs/X_REC75_{p}','NEW_NOBUFFER':'crx/runs/X_ALL75_{p}'}
def load(d):
    d=H/d; a=enrich(d)
    c=pd.read_csv(d/'Credit_Annual.csv').set_index('year')
    a['research_writeoff_nfc']=c['research_writeoff_nfc'] if 'research_writeoff_nfc' in c else 0.
    r=pd.read_csv(d/'ROW_Funding.csv').set_index('year')
    for k in ('fx_converted','fx_face','fx_converted_exports'):
        a[k]=r[k] if k in r else 0.
    return a
work=pd.read_csv(W/'Annual.csv')
rows=[]
for p in ('SQ','F','N3'):
    v1=work[work.case==f'V1_{p}'].set_index('year'); ext=work[work.case==f'Claude_L50_{p}'].set_index('year')
    old=pd.concat([v1,ext[ext.index>2055]])
    frames={'OLD':old}
    for name,path in RUNS.items(): frames[name]=load(path.format(p=p))
    for name,f in frames.items():
        for year,r in f.iterrows():
            rows.append(dict(version=name,policy=p,year=int(year),
                source='unofficial_extension' if name=='OLD' and year>2055 else ('official' if name=='OLD' else 'research'),
                **{k:r.get(k) for k in KEYS}))
data=pd.DataFrame(rows)
data.to_csv(OUT/'data/Annual.csv',index=False,float_format='%.6f')
ix=data.set_index(['version','policy','year'])[KEYS]
diffs=[]
for base in ('OLD','WORK'):
    d=(ix.loc['NEW']-ix.loc[base]).reset_index(); d.insert(0,'comparison',f'NEW_minus_{base}'); diffs.append(d)
pd.concat(diffs).to_csv(OUT/'data/Annual_Differences.csv',index=False,float_format='%.6f')
summary=[]
for (v,p),g in data.groupby(['version','policy'],sort=False):
    g=g.set_index('year'); act=g.nfc_credit_demand>1e-8; ap=g.nfc_credit_approval
    stop=[int(y) for y in g.index[act&(ap<=1e-8)]]
    restart=[int(y) for y in g.index if y-1 in stop and act.loc[y] and ap.loc[y]>1e-8]
    part=[int(y) for y in g.index[act&(ap>1e-8)&(ap<g.nfc_credit_demand-1e-6)]]
    s=dict(version=v,policy=p,first_partial_approval=part[0] if part else '',first_stop=stop[0] if stop else '',
        stop_years=len(stop),restart_years=' '.join(map(str,restart)))
    for y in (2055,2075):
        for k in ('real_gdp','export_claim_close','government_unpaid','nfc_loan_arrears','bank_equity','nfc_credit_demand','nfc_credit_approval'):
            s[f'{k}_{y}']=g[k].get(y)
    for k in ('real_firm_formation','real_market_hh_consumption','household_income'):
        for y in (2055,2075):
            if y in g.index: s[f'cum_{k}_2027_{y}']=g.loc[2027:y,k].sum()
    for k in ('research_writeoff_nfc','fx_converted'):
        s[f'cum_{k}']=g[k].fillna(0).sum() if v!='OLD' else ''
    summary.append(s)
pd.DataFrame(summary).to_csv(OUT/'data/Summary.csv',index=False,float_format='%.3f')
chain=data[data.version.isin(['WORK','NEW'])&data.year.isin([2030,2040,2050,2055,2058,2060,2065,2070,2075])]
chain.to_csv(OUT/'data/Causal_Chain.csv',index=False,float_format='%.3f')
(H/'tmp/metrics.json').write_text(json.dumps(METRICS,ensure_ascii=False))
pd.set_option('display.width',250)
print(pd.DataFrame(summary).set_index(['version','policy']).T.to_string(float_format=lambda v:f'{v:.0f}'))
