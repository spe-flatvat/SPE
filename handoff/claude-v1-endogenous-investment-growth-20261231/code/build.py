"""Self-contained comparison page from out/*.csv.  -> d/Comparison.html"""
import json
from pathlib import Path
import pandas as pd
H=Path('/home/claude/h8'); O=H/'out'
a=pd.read_csv(O/'Annual.csv'); r=pd.read_csv(O/'Response_Annual.csv')
M=[('nominal_gdp','名目GDP'),('real_gdp','実質GDP'),('household_income','家計可処分所得（発生・名目）'),('household_income_real','家計可処分所得（実質）'),('market_consumption','実質消費（市場）'),
 ('desired_real','希望需要（実質）'),('realised_real','実現需要（実質）'),('capacity','生産能力'),('utilization_pct','稼働率（%）'),('desired_over_capacity','希望需要／能力（倍）'),
 ('invest_intended','企業の投資意欲（実質）'),('invest_replacement','うち更新'),('invest_expansion','うち拡張'),('invest_funded','資金を確保した投資'),('invest_unfunded','資金不足で見送り'),('invest_undelivered','供給制約で未執行'),('firm_investment','実質企業投資（実行）'),('capital_close','実質資本（期末）'),
 ('borrow_demand','企業の借入需要（年間・名目）'),('borrow_approved','借入承認'),('borrow_executed','貸出実行'),('nfc_arrears','企業の延滞残高'),
 ('price_level','物価水準（デフレーター）'),('operating_surplus_share','企業の営業余剰／名目GDP'),('import_share','輸入比率'),('exports_real','実質輸出'),('government_orders','政府の実需'),('gov_unexecuted','政府の未執行額（実質）'),('government_unpaid','政府未払（名目残高）'),('export_claim','輸出未収（名目残高）')]
def ser(vers,pols):
    out={}
    for p in pols:
        out[p]={}
        for v,_ in vers:
            g=a[(a.policy==p)&(a.version==v)].set_index('year')
            if not len(g): continue
            out[p][v]={k:[None if (y not in g.index or pd.isna(g.at[y,k])) else round(float(g.at[y,k]),4) for y in range(2026,2076)] for k,_ in M}
    return out
MV=[('V1','旧V1'),('WORK','Work統合（前回）'),('WORK_NEW','Business Work今回'),('CLAUDE_STRUCT','構造改善版（前回）'),('GROWTH','今回版')]
DV=[('CLAUDE_STRUCT','構造改善版（前回）'),('D_INV','受注の投資反映だけ'),('D_IMP','輸入の価格反応だけ'),('GROWTH','今回版（両方）'),('D_WAGE','賃金連動1.0だけ'),('W','今回版＋賃金連動1.0')]
UV=[('GROWTH','今回版'),('X_GOV','政府需要を能力比例'),('X_EXP','輸出を能力比例'),('X_ALL3','両方を能力比例')]
SV=[('GROWTH','今回版'),('S_IMP03','輸入弾性0.3'),('S_IMP10','輸入弾性1.0'),('S_W10','受注の重み1.0'),('S_WORKCOEF','Work係数（価格0.04・輸出0.3）'),('S_UNCOND','採算条件なしの投資（診断）'),('S_NOALLOC','配分の対称化を外す'),('S_NOCFC','減耗の時価評価を外す')]
CV={'SQ':[('GROWTH','今回版'),('C_NOCRED','新規信用を停止'),('C_LOCK','預金拘束'),('C_LOCKNO','預金拘束＋信用停止')],
    'N3':[('GROWTH','今回版'),('C_NOCRED','新規信用を停止'),('S_WORKCOEF','今回版をWork係数で')],'F':[]}
resp={}
for (s,sh,p),g in r.groupby(['set','shock','policy']):
    g=g.set_index('year')
    resp.setdefault(sh,{})[f'{s}|{p}']={k:[None if (y not in g.index or k not in g or pd.isna(g.at[y,k])) else round(float(g.at[y,k]),3) for y in (2035,2036,2040,2045)]
        for k in ('real_gdp','market_consumption','invest_intended','firm_investment','capital_close','capacity','imports_real','exports_real','government_orders','price_level','borrow_executed','government_debt')}
cred={p:ser(v,(p,))[p] for p,v in CV.items() if v}
for name,lst,pol in [('main',MV,'SQ'),('dec',DV,'SQ'),('util',UV,'SQ'),('sens',SV,'SQ')]:
    missing=[v for v,_ in lst if not ((a.version==v)&(a.policy==pol)).any()]
    assert not missing,(name,missing)
payload=json.dumps(dict(m=M,mv=MV,dv=DV,sv=SV,uv=UV,cv=CV,main=ser(MV,('SQ','F','N3')),dec=ser(DV,('SQ',)),sens=ser(SV,('SQ',)),util=ser(UV,('SQ',)),cred=cred,resp=resp),ensure_ascii=False,separators=(',',':'),allow_nan=False)
(H/'d').mkdir(exist_ok=True)
page=(H/'code/page.html').read_text().replace('__DATA__',payload)
(H/'d/Comparison.html').write_text(page)
print('page',len(page))
