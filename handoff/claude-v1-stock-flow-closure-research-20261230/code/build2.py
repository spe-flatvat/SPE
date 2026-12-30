"""Annual comparison tables and the self-contained comparison page.  Reads run folders only; no model code is run."""
import sys, json
from pathlib import Path
H=Path('/home/claude/h4'); W=H/'n/handoff/chatgpt-v1-common-circulation-integration-20261229'
sys.path.insert(0,str(W/'Code'))
import pandas as pd
from Results import enrich
OUT=H/'d2'
METRICS=[('nominal_gdp','名目GDP'),('real_gdp','実質GDP'),('household_income','家計可処分所得（発生）'),
 ('real_market_hh_consumption','実質消費'),('real_firm_formation','実質企業投資'),('government_unpaid','政府未払（残高）'),
 ('government_debt','政府債務（国債）'),('export_claim_close','輸出未収（残高）'),('nfc_loan_arrears','企業延滞（残高）'),
 ('bank_equity','銀行資本'),('bank_capital_ratio_pct','銀行自己資本比率（%）'),('bank_screen_liquidity_signed','銀行の流動性余力（版により定義が異なる）'),
 ('nfc_credit_demand','企業の信用需要（年間）'),('nfc_credit_approval','信用承認（年間）'),('nfc_credit_execution','貸出実行（年間）'),
 ('fx_face','銀行の外貨債権（残高）'),('fx_converted','外貨決済の実行（年間）'),('row_fx_cash_close','海外側の外貨残（残高）')]
EXTRA=['nfc_cash_operating','nfc_deposit','nfc_borrower_room','nfc_dividend_declared','nfc_principal_cash','government_bank_purchase',
 'government_market_issued','research_writeoff_nfc','research_bank_issue','bank_gov_bonds_open']
KEYS=[k for k,_ in METRICS]+EXTRA
def load(d):
    d=H/d; a=enrich(d)
    c=pd.read_csv(d/'Credit_Annual.csv').set_index('year')
    for k in ('research_writeoff_nfc','research_bank_issue'):
        a[k]=c[k] if k in c else 0.
    r=pd.read_csv(d/'ROW_Funding.csv').set_index('year')
    for k in ('fx_converted','fx_face','row_fx_cash_close'):
        a[k]=r[k] if k in r else float('nan')
    a['bank_capital_ratio_pct']=a['bank_capital_ratio']*100 if 'bank_capital_ratio' in a else float('nan')
    return a
work=pd.read_csv(W/'Annual.csv')
MAIN={'WORK':'cr/runs/X_JOIN50_{p}','CLAUDE':'crx2/runs/X_ALL75_{p}','SAFE':'s0/runs/X_GFCR_SAFE75_{p}','NEW':'s6/runs/X_ALLC_{p}'}
SENS={'H75':'s1/runs/X_H75_{p}','FXBASIS':'s2/runs/X_R_C75_{p}','IRR3':'s2/runs/X_R_IRR3_{p}','IRR5':'s6/runs/X_IRR5C_{p}',
      'RATE2':'s6/runs/X_RATE2C_{p}','YLD':'s7/runs/X_YLD_{p}','COV':'s3/runs/X_COV_{p}','FXOFF':'s2/runs/X_R_FXOFF_{p}',
      'GOVRATE':'s4/runs/X_GR_DIAG'}
rows=[]; sens=[]
def add(target,name,p,f,source):
    for year,r in f.iterrows():
        target.append(dict(version=name,policy=p,year=int(year),source=source,**{k:r.get(k) for k in KEYS}))
for p in ('SQ','F','N3'):
    v1=work[work.case==f'V1_{p}'].set_index('year').copy(); ext=work[work.case==f'Claude_L50_{p}'].set_index('year').copy()
    for f in (v1,ext):
        if 'bank_capital_ratio' in f: f['bank_capital_ratio_pct']=f['bank_capital_ratio']*100
    add(rows,'OLD',p,v1,'official'); add(rows,'OLD',p,ext[ext.index>2055],'unofficial_extension')
    for name,path in MAIN.items(): add(rows,name,p,load(path.format(p=p)),'research')
    for name,path in SENS.items():
        d=path.format(p=p)
        if name=='GOVRATE' and p!='SQ': continue
        if (H/d/'Credit_Annual.csv').exists(): add(sens,name,p,load(d),'research')
data=pd.DataFrame(rows); sdata=pd.DataFrame(sens)
data.to_csv(OUT/'data/Annual.csv',index=False,float_format='%.6f')
sdata.to_csv(OUT/'data/Sensitivity_Annual.csv',index=False,float_format='%.6f')
ix=data.set_index(['version','policy','year'])[KEYS].apply(pd.to_numeric,errors='coerce')
diffs=[]
for base in ('OLD','WORK','CLAUDE','SAFE'):
    d=(ix.loc['NEW']-ix.loc[base]).reset_index(); d.insert(0,'comparison',f'NEW_minus_{base}'); diffs.append(d)
pd.concat(diffs).to_csv(OUT/'data/Annual_Differences.csv',index=False,float_format='%.6f')
summary=[]
for (v,p),g in pd.concat([data,sdata]).groupby(['version','policy'],sort=False):
    g=g.set_index('year'); dem=pd.to_numeric(g.nfc_credit_demand,errors='coerce'); ap=pd.to_numeric(g.nfc_credit_approval,errors='coerce')
    act=dem>1e-8
    stop=[int(y) for y in g.index[act&(ap<=1e-8)]]
    restart=[int(y) for y in g.index if y-1 in stop and act.loc[y] and ap.loc[y]>1e-8]
    part=[int(y) for y in g.index[act&(ap>1e-8)&(ap<dem-1e-6)]]
    s=dict(version=v,policy=p,first_partial_approval=part[0] if part else '',first_stop=stop[0] if stop else '',
        stop_years=len(stop),restart_years=' '.join(map(str,restart)))
    for y in (2055,2075):
        for k in ('nominal_gdp','real_gdp','household_income','real_market_hh_consumption','real_firm_formation','government_unpaid',
                  'government_debt','export_claim_close','nfc_loan_arrears','bank_equity'):
            s[f'{k}_{y}']=g[k].get(y)
    for k in ('real_firm_formation','real_market_hh_consumption','household_income','real_gdp'):
        for y in (2055,2075):
            if y in g.index: s[f'cum_{k}_2027_{y}']=pd.to_numeric(g.loc[2027:y,k],errors='coerce').sum()
    for k in ('research_writeoff_nfc','research_bank_issue','fx_converted'):
        s[f'cum_{k}']=pd.to_numeric(g[k],errors='coerce').fillna(0).sum()
    summary.append(s)
summ=pd.DataFrame(summary); summ.to_csv(OUT/'data/Summary.csv',index=False,float_format='%.3f')
# government arrears by creditor and item; external flows
cred=[]; extf=[]
for label,paths in (('SAFE',MAIN['SAFE']),('NEW',MAIN['NEW']),('IRR5',SENS['IRR5'])):
    for p in ('SQ','F','N3'):
        d=H/paths.format(p=p)
        if not (d/'Claim_Roll.csv').exists(): continue
        c=pd.read_csv(d/'Claim_Roll.csv'); c=c[(c.debtor=='GOV')&c.year.isin([2045,2055,2065,2075])]
        cred.append(c.groupby(['year','holder','item'],as_index=False)['close'].sum().assign(version=label,policy=p))
        t=pd.read_csv(d/'Transactions.csv'); e=pd.read_csv(d/'External_Finance_Annual.csv').set_index('year')
        rf=pd.read_csv(d/'ROW_Funding.csv').set_index('year')
        x=pd.DataFrame({'row_pays_accrued':t[t.payer=='ROW'].groupby('year').amount_nominal_trn.sum(),
                        'japan_pays_accrued':t[t.payee=='ROW'].groupby('year').amount_nominal_trn.sum()})
        x['balance_japan_surplus']=x.row_pays_accrued-x.japan_pays_accrued
        for k in ('closing_export_claim','export_new_unpaid','export_old_recovery','current_export_cash'): x[k]=e[k]
        for k in ('issue','coupon_paid','fx_wanted','fx_converted','fx_face','row_fx_cash_close','row_bond_face'):
            if k in rf: x[k]=rf[k]
        extf.append(x.reset_index().assign(version=label,policy=p))
pd.concat(cred).to_csv(OUT/'data/Gov_Arrears_Creditors.csv',index=False,float_format='%.6f')
pd.concat(extf).to_csv(OUT/'data/External_Flows.csv',index=False,float_format='%.6f')

# ---- page
def series(frame,vers):
    out={}
    for p in ('SQ','F','N3'):
        out[p]={}
        for v in vers:
            g=frame[(frame.policy==p)&(frame.version==v)].set_index('year')
            if not len(g): continue
            out[p][v]={k:[None if (y not in g.index or pd.isna(g.at[y,k])) else round(float(g.at[y,k]),2) for y in range(2026,2076)] for k,_ in METRICS}
    return out
mainv=[('OLD','旧正式'),('WORK','Work統合'),('CLAUDE','前回Claude'),('SAFE','最新SAFE'),('NEW','今回')]
sensv=[('NEW','今回'),('H75','信用審査のみ修正'),('IRR5','金利リスク上限5年'),('RATE2','国債金利2%'),('YLD','上限5年＋2%＋家計反応')]
both=pd.concat([data,sdata])
stops={}
for _,r in summ.iterrows():
    stops.setdefault(r.policy,{})[r.version]=[None if r.first_partial_approval=='' else int(r.first_partial_approval),
        None if r.first_stop=='' else int(r.first_stop),int(r.stop_years),r.restart_years or None]
table={}
for _,r in summ.iterrows():
    table.setdefault(r.policy,{})[r.version]=[None if pd.isna(r.get(k)) else round(float(r[k]),1) for k in
        ('real_gdp_2075','real_market_hh_consumption_2075','real_firm_formation_2075','government_unpaid_2075','export_claim_close_2075','nfc_loan_arrears_2075')]
payload=json.dumps(dict(m=METRICS,main=series(data,[v for v,_ in mainv]),sens=series(both,[v for v,_ in sensv]),
    mv=mainv,sv=sensv,stops=stops,table=table),ensure_ascii=False,separators=(',',':'),allow_nan=False)
page=(H/'code/page2.html').read_text()
(OUT/'Comparison.html').write_text(page.replace('__DATA__',payload))
print(summ.set_index(['version','policy'])[['real_gdp_2075','real_market_hh_consumption_2075','real_firm_formation_2075','government_unpaid_2075',
    'export_claim_close_2075','nfc_loan_arrears_2075','first_stop','stop_years']].to_string(float_format=lambda v:f'{v:.1f}'))
print(summ.set_index(['version','policy'])[['cum_real_market_hh_consumption_2027_2075','cum_real_firm_formation_2027_2075','cum_real_gdp_2027_2075']].to_string(float_format=lambda v:f'{v:.0f}'))
