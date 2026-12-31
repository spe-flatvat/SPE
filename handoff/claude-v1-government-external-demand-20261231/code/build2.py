"""Self-contained comparison page from out/*.csv.  -> d/Comparison.html"""
import json
from pathlib import Path
import numpy as np, pandas as pd
H = Path('/home/claude/h10'); O = H / 'out'
a = pd.read_csv(O / 'Annual.csv'); r = pd.read_csv(O / 'Response_Annual.csv')
ic = pd.read_csv(O / 'Initial_Condition.csv'); sup = pd.read_csv(O / 'Supply_Decomposition.csv')
M = [('real_gdp', '実質GDP'), ('nominal_gdp', '名目GDP'), ('capacity', '生産能力'), ('desired_real', '希望需要（実質）'),
     ('desired_over_capacity', '希望需要／能力（倍）'), ('utilization_pct', '稼働率（%）'), ('price_level', '物価水準'), ('inflation_pct', '物価上昇率（%）'),
     ('market_consumption', '実質消費'), ('household_income', '家計可処分所得（名目）'), ('household_income_real', '家計可処分所得（実質）'),
     ('saving_real', '家計貯蓄（実質）'), ('real_wage_per_labour', '実質賃金（労働投入1単位）'), ('firm_investment', '実質企業投資'),
     ('invest_intended', '企業の投資意欲'), ('capital_close', '実質資本'), ('borrow_executed', '企業向け貸出実行'), ('nfc_arrears', '企業の延滞残高'),
     ('gov_orders', '政府の実需（実現）'), ('gov_unexecuted', '政府の未執行'), ('government_unpaid', '政府未払（名目）'), ('government_debt_ratio_pct', '政府債務／名目GDP（%）'),
     ('gov_payroll', '政府人件費（実質）'), ('gov_supplies', '政府物件費（実質）'), ('gov_inkind_medical_care', '医療・介護など現物給付（実質）'),
     ('gov_investment', '公共投資（実質）'), ('gov_cfc', '政府の固定資本減耗（実質）'), ('public_capital', '公共資本ストック'),
     ('export_orders', '輸出受注（実質）'), ('exports_real', '実現輸出（実質）'), ('export_unfilled', '供給できなかった受注'),
     ('export_claim', '輸出未収残高（名目）'), ('claim_gdp_pct', '輸出未収／名目GDP（%）'), ('imports_real', '実質輸入'), ('trade_balance_gdp_pct', '貿易収支／名目GDP（%）'), ('fx_index', '為替（外貨の円価格、2027=1）')]
a['claim_gdp_pct'] = 100 * a.export_claim / a.nominal_gdp
a['trade_balance_gdp_pct'] = 100 * a.price_level * (a.exports_real - a.imports_real) / a.nominal_gdp
for k, _ in M:
    if k not in a:
        a[k] = np.nan
idx = a.set_index(['policy', 'version', 'year']).sort_index()
series = {}
for (p, v), g in a.groupby(['policy', 'version']):
    g = g.set_index('year')
    series.setdefault(p, {})[v] = {k: [None if (y not in g.index or pd.isna(g.at[y, k]) or not np.isfinite(float(g.at[y, k]))) else round(float(g.at[y, k]), 4)
                                       for y in range(2026, 2076)] for k, _ in M}
T = [(k, n) for k, n in M if k in ('real_gdp', 'capacity', 'desired_over_capacity', 'price_level', 'market_consumption', 'household_income_real',
                                   'firm_investment', 'gov_orders', 'exports_real', 'imports_real', 'claim_gdp_pct')]
pick = lambda *ks: [x for x in M if x[0] in ks]
sections = [
    dict(id='main', type='series', title='版の比較', versions=[('V1', '旧V1'), ('WORK_PREV', 'Work前回'), ('WORK_CAL', 'Work較正版'), ('PRIOR', 'Claude前回'), ('NEW', '今回（公共資本＋海外需要）'), ('BOP2', '今回＋収支為替0.2')],
         note='旧V1の2056年度以降は研究用の延長値です。Work較正版のSQは30年計算です。Workの列は同社の年次集計をそのまま表示し、再計算していません。定義が版で違う指標があります。「今回」と「今回＋収支為替」はどちらも研究案で、推奨版ではありません。', table=T, charts=M),
    dict(id='dem', type='series', title='需要の内訳：前回と今回', versions=[('PRIOR', 'Claude前回'), ('NEW', '今回')], note='政府の内訳は実現ベースです。',
         table=pick('gov_payroll', 'gov_supplies', 'gov_inkind_medical_care', 'gov_investment', 'gov_cfc', 'gov_unexecuted', 'market_consumption', 'firm_investment', 'export_orders', 'exports_real', 'imports_real'),
         years=[2027, 2035, 2056, 2075], charts=pick('gov_payroll', 'gov_supplies', 'gov_inkind_medical_care', 'gov_investment', 'gov_unexecuted', 'export_orders', 'exports_real', 'export_unfilled')),
    dict(id='sw', type='series', title='切り分け：政府だけ・海外だけ・両方', versions=[('PRIOR', 'どちらも無し'), ('GOV', '政府（公共資本）だけ'), ('EXT', '海外需要だけ'), ('NEW', '両方'), ('BOP2', '両方＋収支為替0.2'), ('BOP5', '両方＋収支為替0.5')],
         table=T, charts=pick('desired_over_capacity', 'price_level', 'capacity', 'exports_real', 'export_orders', 'claim_gdp_pct', 'trade_balance_gdp_pct', 'fx_index', 'firm_investment', 'gov_investment', 'public_capital', 'market_consumption')),
    dict(id='sens', type='series', policy='SQ', title='海外需要の置き方への依存（SQ）', note='「シェア」は世界の実質GDPに対する日本の輸出の年次傾向です。',
         versions=[('NEW', '-1%/年'), ('S_X0', '0%/年'), ('S_X0_PARTIAL', '0%/年（途中まで）'), ('S_X2', '-2%/年'), ('S_ETA', '弾性1.25'), ('S_X1NF', '為替調整なし'), ('S_FX1', '為替λ=1'), ('S_G5', '公共資本の人口弾力性0.5')],
         table=T, charts=pick('export_orders', 'exports_real', 'desired_over_capacity', 'price_level', 'capacity', 'claim_gdp_pct', 'fx_index', 'gov_investment')),
    dict(id='link', type='series', title='資本財価格を物価全体に揃えた診断（2055年度まで）', note='現行は実質の資本形成を物価全体より低い資本財価格で換算しています。揃えると生産能力が下がります。前回条件のSQとFは、この診断では数値が発散して計算できません。',
         versions=[('PRIOR', 'Claude前回'), ('LINK_PRIOR', '前回・価格を揃える'), ('NEW', '今回'), ('LINK_NEW', '今回・価格を揃える')], years=[2035, 2055], table=T, charts=pick('capacity', 'capital_close', 'firm_investment', 'price_level', 'desired_over_capacity')),
    dict(id='coef', type='series', title='前回の賃金・金利研究、Work係数との組合せ', note='F にWork係数の計算はありません。', versions=[('NEW', '今回'), ('PRIOR_PWR', '前回＋賃金・資産・金利'), ('NEW_PWR', '今回＋賃金・資産・金利'), ('WCOEF', '前回＋Work係数'), ('NEW_WCOEF', '今回＋Work係数'), ('NEW_WCOEF_PARTIAL', '今回＋Work係数（途中まで）')],
         table=T, charts=pick('desired_over_capacity', 'price_level', 'real_gdp', 'capacity', 'exports_real', 'market_consumption', 'firm_investment', 'claim_gdp_pct')),
]


def fm(v, d=3):
    return '—' if pd.isna(v) else f'{v:.{d}f}'


# initial condition
names = dict(BASE='基準（複合リスク・非労働−0.5%）', NORISK='複合リスクなし', NOAC='非労働成長0%', NEITHER='両方なし', NEW='今回（両研究スイッチ）')
cols = [('capacity', '能力'), ('desired_real', '希望需要'), ('desired_over_capacity', '需要／能力'), ('gov_orders', '政府'), ('market_consumption', '消費'), ('firm_investment', '投資'), ('exports_real', '輸出'), ('price_level', '物価')]
tabs = [dict(title=f'{y}年度', head=['条件'] + [c[1] for c in cols],
             rows=[[names[c]] + [fm(row[k], 3 if k in ('desired_over_capacity', 'price_level') else 1) for k, _ in cols] for c in names for _, row in ic[(ic.case == c) & (ic.year == y)].iterrows()])
        for y in (2027, 2030, 2035)]
sections.append(dict(type='table', title='初期の需要超過はどこから来るか（SQ）', note='2026年度の固定点は需要580＝能力580で整合しています。', tables={'all': tabs}))
# supply
vn = dict(PRIOR='Claude前回', NEW='今回', EXT='海外需要だけ', GOV='政府だけ', BOP2='今回＋収支為替0.2', NEW_PWR='今回＋賃金・資産・金利')
sc = [('total', '能力の対数変化'), ('labour', '労働'), ('technology', '技術'), ('capital', '資本'), ('disruption', '災害等の回復'), ('residual', '残差')]
tabs = {p: [dict(title=f'2027→{y}年度', head=['版'] + [c[1] for c in sc],
                 rows=[[vn[v]] + [fm(row[k]) for k, _ in sc] for v in vn for _, row in sup[(sup.version == v) & (sup.policy == p) & (sup.to == y)].iterrows()])
            for y in (2056, 2075)] for p in ('SQ', 'F', 'N3')}
sections.append(dict(type='table', title='能力が下がる理由（供給側）', tables=tabs))
# responses
sn = dict(A='Claude前回', GX='今回', SL_A='前回・能力1.4倍（診断）', SL_GX='今回・能力1.4倍（診断）')
rk = [('real_gdp', '実質GDP'), ('market_consumption', '実質消費'), ('firm_investment', '実質企業投資'), ('gov_orders', '政府の実需'), ('gov_unexecuted', '政府の未執行'),
      ('exports_real', '実質輸出'), ('imports_real', '実質輸入'), ('price_level', '物価水準'), ('capacity', '生産能力'), ('household_income_real', '実質可処分所得'), ('desired_over_capacity', '需要／能力')]
tabs = {}
for p in ('SQ', 'F', 'N3'):
    out = []
    for shock, label in (('ORDER', '政府投資予算 +1兆円'), ('INCOME', '家計給付 +1兆円')):
        for s in sn:
            g = r[(r.set == s) & (r.shock == shock) & (r.policy == p)].set_index('year')
            if not len(g):
                continue
            base = ' / '.join(f'{g.at[y, "base_desired_over_capacity"]:.3f}' for y in (2035, 2045))
            out.append(dict(title=f'{label}：{sn[s]}（対照の需要／能力 2035・2045年度 {base}）', head=['指標', '当年', '1年後', '5年後', '10年後'],
                            rows=[[n] + [fm(g.at[y, k]) for y in (2035, 2036, 2040, 2045)] for k, n in rk]))
    tabs[p] = out
sections.append(dict(type='table', title='2035年度に1回だけ追加した場合（対照との差）', note='能力1.4倍は、余力がある場合の反応を見るための診断用で、現実の想定ではありません。', tables=tabs))
warn = (H / 'code/warn.txt').read_text().strip()
payload = json.dumps(dict(series=series, sections=sections), ensure_ascii=False, separators=(',', ':'), allow_nan=False)
page = (H / 'code/page2.html').read_text().replace('__DATA__', payload).replace('__WARN__', warn)
(H / 'd/Comparison.html').write_text(page)
print('page', len(page))
