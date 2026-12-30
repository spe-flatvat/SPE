"""Self-contained comparison page from out/*.csv.  -> d/Comparison.html"""
import json
from pathlib import Path
import pandas as pd
H=Path('/home/claude/h6'); O=H/'out'
a=pd.read_csv(O/'Annual.csv'); r=pd.read_csv(O/'Response_Annual.csv')
M=[('real_gdp','実質GDP'),('market_consumption','実質消費（市場）'),('firm_investment','実質企業投資'),('capital_close','実質資本（期末）'),('capacity','生産能力'),
 ('desired_over_capacity','希望需要／能力（倍）'),('utilization_pct','稼働率（%）'),('price_level','物価水準（デフレーター）'),('nominal_gdp','名目GDP'),('household_income','家計可処分所得（名目）'),
 ('operating_surplus_share','企業の営業余剰／名目GDP'),('cfc_share','固定資本減耗／名目GDP'),('exports_real','実質輸出'),('government_orders','政府の実需'),('gov_unexecuted','政府の未執行額（実質）'),
 ('credit_execution','企業の貸出実行（年間・名目）'),('government_unpaid','政府未払（名目残高）'),('export_claim','輸出未収（名目残高）')]
def ser(vers,pols):
    out={}
    for p in pols:
        out[p]={}
        for v,_ in vers:
            g=a[(a.policy==p)&(a.version==v)].set_index('year')
            if not len(g): continue
            out[p][v]={k:[None if (y not in g.index or pd.isna(g.at[y,k])) else round(float(g.at[y,k]),4) for y in range(2026,2076)] for k,_ in M}
    return out
MV=[('V1','旧V1'),('WORK','Work統合'),('CLAUDE_PREV','Claude前回'),('STRUCT','構造改善版')]
DV=[('WORK','Work統合'),('D_CFC','①減耗の時価評価'),('D_CAP','①＋②投資の資本費用基準'),('D_PRICE','③需給価格'),('D_EXP','④輸出の価格反応'),('D_ALLOC','⑤対称配分'),('D_SHIFT','⑥消費の投資振替を停止'),('STRUCT','全部（構造改善版）')]
SV=[('STRUCT','構造改善版'),('S_PRICE25','価格係数0.25'),('S_EXP10','輸出弾性1.0'),('S_KHIGH','資本係数+15%'),('S_KLOW','資本係数−15%'),('S_SHIFTON','投資振替を残す'),('S_ALLOCALL','社会保障も対称配分'),('S_NOPRICE','価格2件を外す')]
def present(v): return [x for x in v if ((a.version==x[0])&(a.policy=='SQ')).any()]
resp={}
for (s,sh,p),g in r.groupby(['set','shock','policy']):
    g=g.set_index('year')
    resp.setdefault(sh,{})[f'{s}|{p}']={k:[None if (y not in g.index or k not in g or pd.isna(g.at[y,k])) else round(float(g.at[y,k]),3) for y in (2035,2036,2040,2045)]
        for k in ('real_gdp','market_consumption','firm_investment','capital_close','exports_real','government_orders','price_level','hh_saving_nominal','government_debt')}
payload=json.dumps(dict(m=M,mv=MV,dv=present(DV),sv=present(SV),main=ser(MV,('SQ','F','N3')),dec=ser(present(DV),('SQ',)),sens=ser(present(SV),('SQ',)),resp=resp),ensure_ascii=False,separators=(',',':'),allow_nan=False)
(H/'d').mkdir(exist_ok=True)
(H/'d/Comparison.html').write_text((H/'code/page.html').read_text().replace('__DATA__',payload))
print('page',len(payload),[x[0] for x in present(DV)],[x[0] for x in present(SV)])
