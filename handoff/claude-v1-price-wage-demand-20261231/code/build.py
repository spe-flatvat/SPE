"""Self-contained comparison page from out/*.csv.  -> d/Comparison.html"""
import json
from pathlib import Path
import pandas as pd
H=Path('/home/claude/h9'); O=H/'out'
a=pd.read_csv(O/'Annual.csv'); r=pd.read_csv(O/'Response_Annual.csv'); sh=pd.read_csv(O/'Price_Shock.csv')
M=[('nominal_gdp','名目GDP'),('real_gdp','実質GDP'),('household_income','家計可処分所得（発生・名目）'),('household_income_real','家計可処分所得（実質）'),('market_consumption','実質消費（市場）'),
 ('saving_real','家計貯蓄（実質）'),('saving_rate_pct','家計貯蓄率（%）'),('deposits_real','家計預金（実質）'),('wage_bill','賃金総額（名目）'),('real_wage_per_labour','実質賃金（労働投入1単位、指数）'),('labour_share_pct','労働分配率（賃金／名目GDP、%）'),('operating_surplus_share_pct','企業の営業余剰／名目GDP（%）'),
 ('price_level','物価水準（デフレーター）'),('inflation_pct','物価上昇率（%）'),('policy_rate_pct','政策金利（%）'),('real_policy_rate_pct','実質政策金利（%）'),
 ('desired_real','希望需要（実質）'),('realised_real','実現需要（実質）'),('capacity','生産能力'),('utilization_pct','稼働率（%）'),('desired_over_capacity','希望需要／能力（倍）'),
 ('invest_intended','企業の投資意欲（実質）'),('invest_funded','資金を確保した投資'),('firm_investment','実質企業投資（実行）'),('capital_close','実質資本（期末）'),('borrow_executed','貸出実行'),('nfc_arrears','企業の延滞残高'),
 ('government_orders','政府の実需'),('gov_unexecuted','政府の未執行額（実質）'),('government_unpaid','政府未払（名目残高）'),('government_debt_ratio_pct','政府債務／名目GDP（%）'),('exports_real','実質輸出'),('imports_real','実質輸入'),('export_claim','輸出未収（名目残高）')]
def ser(vers,pols):
    out={}
    for p in pols:
        for v,_ in vers:
            g=a[(a.policy==p)&(a.version==v)].set_index('year')
            if not len(g): continue
            out.setdefault(p,{})[v]={k:[None if (y not in g.index or pd.isna(g.at[y,k])) else round(float(g.at[y,k]),4) for y in range(2026,2076)] for k,_ in M}
    return out
MV=[('V1','旧V1'),('WORK','Work統合（以前）'),('WORK_NEW','Business Work（前回）'),('CLAUDE_STRUCT','構造改善版'),('GROWTH','前回版'),('PW','賃金＋資産'),('PWR','賃金＋資産＋金利')]
DV=[('GROWTH','前回版'),('D_WAGE','賃金だけ'),('D_WEALTH','実質資産だけ'),('D_RATE','金利反応だけ（利上げなし）'),('D_RULE','利上げの所得効果だけ'),('D_RATERULE','金利反応＋利上げ'),('D_EROS','政府の物価調整')]
WV=[('GROWTH','現行'),('W_A75','生産性連動0.75'),('W_A100','完全連動1.0（診断）'),('D_WAGE','候補 β.5 λ.3 γ.1 α.7'),('W_B1','候補で物価反映1.0'),('W_B0','候補で物価反映0')]
AV=[('GROWTH','前回版'),('A_ANCHOR','予算を2%経路に固定'),('PWR','賃金＋資産＋金利'),('A_ANCHOR_PWR','賃金＋資産＋金利＋予算固定')]
SV=[('GROWTH','前回版'),('PWR','賃金＋資産＋金利'),('S_STRONG','反応を強く（消費1・投資3・資産.05）'),('S_RULE3','利上げ係数3')]
CV=[('GROWTH','前回版'),('S_PRICE004','価格係数0.04だけ'),('S_EXP03','輸出弾性0.3だけ'),('S_WORKCOEF','両方'),('PW','賃金＋資産'),('S_WORK_PW','賃金＋資産＋両方')]
KV=[('GROWTH','0.1（前回版）'),('S_K05OFF','0.5（前回版）'),('PWR','0.1（賃金＋資産＋金利）'),('S_K03','0.3（賃金＋資産＋金利）'),('S_K05','0.5（賃金＋資産＋金利）')]
for name,lst,pols in [('kv',KV,('SQ',)),('mv',MV,('SQ','F','N3')),('dv',DV,('SQ',)),('wv',WV,('SQ',)),('sv',SV,('SQ',)),('cv',CV,('N3',))]:
    missing=[(v,p) for v,_ in lst for p in pols if not ((a.version==v)&(a.policy==p)).any()]
    if missing: print('missing',name,missing)
    assert not missing
resp={}
for (s,shk,p),g in r.groupby(['set','shock','policy']):
    g=g.set_index('year')
    resp.setdefault(shk,{})[f'{s}|{p}']={k:[None if (y not in g.index or k not in g or pd.isna(g.at[y,k])) else round(float(g.at[y,k]),3) for y in (2035,2036,2040,2045)]
        for k in ('real_gdp','market_consumption','invest_intended','firm_investment','capital_close','capacity','imports_real','exports_real','government_orders','price_level','borrow_executed','government_debt')}
NAMES=[('OFF','前回版'),('WEALTH','実質資産'),('WAGE','賃金'),('RATE','金利反応（利上げなし）'),('RR','金利反応＋利上げ'),('PWR','賃金＋資産＋金利')]
shock=[]
for c,n in NAMES:
    g=sh[sh.case==c].set_index('year')
    shock.append(dict(name=n,**{k:[round(float(g.at[y,k]),3) for y in (2035,2036,2040,2045)] for k in g.columns if k.endswith('_pct') and k!='saving_rate_pct' and k!='policy_rate_pct'}))
payload=json.dumps(dict(m=M,mv=MV,dv=DV,wv=WV,av=AV,sv=SV,cv=CV,kv=KV,kap=ser(KV,('SQ',)),main=ser(MV,('SQ','F','N3')),dec=ser(DV,('SQ',)),wage=ser(WV,('SQ',)),anch=ser(AV,('SQ','F','N3')),sens=ser(SV,('SQ',)),cred=ser(CV,('N3',)),shock=shock,resp=resp),ensure_ascii=False,separators=(',',':'),allow_nan=False)
page=(H/'code/page.html').read_text().replace('__DATA__',payload)
(H/'d/Comparison.html').write_text(page)
print('page',len(page))
