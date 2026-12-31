"""Self-contained comparison page from out/*.csv.  -> d/Comparison.html"""
import json
from pathlib import Path
import numpy as np, pandas as pd
H = Path('/home/claude/h11'); O = H / 'out'
a = pd.read_csv(O / 'Annual.csv'); r = pd.read_csv(O / 'Response.csv'); sup = pd.read_csv(O / 'Supply_Decomposition.csv')
br = pd.read_csv(O / 'Initial_Bridge.csv'); dem = pd.read_csv(O / 'Demand_Decomposition.csv')
M = [('real_gdp', '実質GDP'), ('nominal_gdp', '名目GDP'), ('capacity', '生産能力'), ('desired_real', '希望需要（実質）'),
     ('desired_over_capacity', '希望需要／能力（倍）'), ('utilization_pct', '稼働率（%）'), ('price_level', '物価水準'), ('inflation_pct', '物価上昇率（%）'),
     ('capital_price_over_price', '資本財価格／物価（倍）'), ('consumption_real', '実質消費'), ('household_income', '家計可処分所得（名目）'),
     ('household_income_real', '家計可処分所得（実質）'), ('saving_rate_pct', '家計貯蓄率（%）'), ('firm_investment_real', '実質企業投資（資本財価格で換算）'),
     ('firm_investment_at_gdp_price', '企業投資（物価全体で換算）'), ('firm_investment_nominal', '名目企業投資'), ('capital_close', '実質資本'),
     ('depreciation_real', '実質の減耗'), ('depreciation_nominal', '名目の減耗'), ('gov_orders', '政府の実需'), ('exports_real', '実質輸出'),
     ('export_orders', '輸出受注（実質）'), ('imports_real', '実質輸入'), ('export_claim', '輸出未収残高（名目）'),
     ('export_claim_over_gdp_pct', '輸出未収／名目GDP（%）'), ('borrow_executed', '企業向け貸出実行'), ('nfc_arrears', '企業の延滞残高'),
     ('government_debt_ratio_pct', '政府債務／名目GDP（%）')]
for k, _ in M:
    if k not in a:
        a[k] = np.nan
series = {}
for (p, v), g in a.groupby(['policy', 'version']):
    g = g.set_index('year')
    series.setdefault(p, {})[v] = {k: [None if (y not in g.index or pd.isna(g.at[y, k]) or not np.isfinite(float(g.at[y, k]))) else round(float(g.at[y, k]), 4)
                                       for y in range(2026, 2076)] for k, _ in M}
T = [x for x in M if x[0] in ('real_gdp', 'capacity', 'desired_over_capacity', 'price_level', 'capital_price_over_price', 'consumption_real',
                              'household_income_real', 'firm_investment_real', 'capital_close', 'export_claim_over_gdp_pct')]
pick = lambda *ks: [x for x in M if x[0] in ks]
sections = [
    dict(id='main', type='series', title='版の比較', versions=[('V1', '旧V1'), ('WORK_CAL', 'Work較正版'), ('PRIOR', 'Claude先行'), ('PRIOR_EXT', 'Claude前回（公共資本＋海外需要）'),
         ('PRICE', '今回・価格整合のみ'), ('INITIAL', '今回・初期整合のみ'), ('BOTH', '今回・両方'), ('BOTH_EXT', '今回・両方＋公共資本＋海外需要')],
         note='旧V1の2056年度以降は研究用の延長値です。旧V1とWorkの列は各納品の年次値をそのまま表示し、定義が違う指標があります。「今回」はすべて研究案で、推奨版ではありません。', table=T, charts=M),
    dict(id='init', type='series', title='初期整合の内訳（SQ）', versions=[('PRIOR', 'Claude先行'), ('INITIAL_APC_ONLY', '消費性向だけ'), ('INITIAL_IMPORT_ONLY', '輸入係数だけ'), ('INITIAL', '両方')],
         policy='SQ', table=T, charts=pick('desired_over_capacity', 'consumption_real', 'imports_real', 'price_level', 'capacity', 'firm_investment_real')),
    dict(id='price', type='series', title='資本財価格の置き方への依存（SQ）', policy='SQ', note='相対価格の趨勢は2014→2024年度のSNAの年+0.39%を延長した仮定です。',
         versions=[('PRIOR', '固定トレンド（先行）'), ('BOTH', '国内＋輸入価格＋相対趨勢'), ('BOTH_REL0', '相対趨勢なし'), ('BOTH_NOIMPORTPRICE', '輸入価格なし')],
         table=T, charts=pick('capital_price_over_price', 'firm_investment_real', 'firm_investment_at_gdp_price', 'capital_close', 'capacity', 'depreciation_nominal', 'desired_over_capacity')),
    dict(id='cross', type='series', title='限定交差診断：海外需要・公共投資・収支為替', versions=[('BOTH', '今回・両方'), ('BOTH_EXPORTDEMAND', '＋海外需要'), ('BOTH_PUBCAP', '＋公共資本'), ('BOTH_EXT', '＋海外需要＋公共資本'), ('BOTH_BOPFX', '＋海外需要＋収支為替0.2'), ('BOTH_EXT_30Y', '＋両方（N3は2056年度まで）')],
         note='N3の「＋海外需要」は非有限値で停止し、結果がありません。', table=T, charts=pick('desired_over_capacity', 'price_level', 'exports_real', 'export_claim_over_gdp_pct', 'capacity', 'firm_investment_real')),
    dict(id='work', type='series', policy='SQ', title='Work較正係数との併用（SQ）', versions=[('WORK_CAL', 'Work較正版'), ('BOTH', '今回・両方'), ('BOTH_WORKCOEF', '今回・両方＋Work係数')],
         table=T, charts=pick('desired_over_capacity', 'price_level', 'real_gdp', 'exports_real', 'imports_real')),
]


def fm(v, d=3):
    return '—' if pd.isna(v) else f'{v:.{d}f}'


cn = {'2026_MODEL_FIXED': '2026固定値', 'SNA_FY2024_SHARES_x580': 'SNA2024構成×580', '2027_PRIOR': '2027先行', '2027_APC_ONLY': '消費性向だけ',
      '2027_IMPORT_ONLY': '輸入係数だけ', '2027_INITIAL': '初期整合', '2027_PRICE': '価格整合', '2027_BOTH': '両方',
      '2027_NOSHOCK_PRIOR': 'ショックなし・先行', '2027_NOSHOCK_INITIAL': 'ショックなし・初期整合', '2027_NOSHOCK_BOTH': 'ショックなし・両方'}
it = {'household_total_fixed': '家計消費（固定行・内訳なし）', 'household_market': '家計消費（市場）', 'owner_rent': '持ち家の帰属家賃', 'npish': '非営利団体消費',
      'unidentified_fixed': '未同定の需要（固定行）', 'government_current': '政府消費', 'government_investment': '公共投資', 'firm_investment': '企業投資（希望）',
      'housing': '住宅投資（希望）', 'npish_investment': '非営利投資', 'exports': '輸出（受注）', 'imports': '輸入（控除）', 'wedge_and_other': '価格差・その他',
      'desired_total': '希望需要合計', 'capacity': '生産能力', 'desired_over_capacity': '需要／能力'}
br = br.set_index('item')
tabs = [dict(title=t, head=['項目'] + [cn[c] for c in cs], rows=[[it[i]] + [fm(br.at[i, c], 3 if i == 'desired_over_capacity' else 1) for c in cs] for i in br.index])
        for t, cs in (('固定点から2027年度への橋渡し', ['2026_MODEL_FIXED', 'SNA_FY2024_SHARES_x580', '2027_PRIOR', '2027_APC_ONLY', '2027_IMPORT_ONLY', '2027_INITIAL', '2027_BOTH']),
                      ('複合リスクと非労働成長を外した再構成', ['SNA_FY2024_SHARES_x580', '2027_NOSHOCK_PRIOR', '2027_NOSHOCK_INITIAL', '2027_NOSHOCK_BOTH']))]
sections.insert(1, dict(type='table', title='初期需給の接続表（SQ、実質兆円）', note='固定行は内訳を持たないため、同じ式の内訳は2027年度で示します。SNA構成は2024年度の名目構成比を580に当てはめた参照値で、合計は一致しても内訳は一致しません。', tables={'all': tabs}))
vn = dict(PRIOR='Claude先行', PRICE='価格整合', INITIAL='初期整合', BOTH='両方')
sc = [('total', '能力の対数変化'), ('labour', '労働'), ('technology', '技術'), ('capital', '資本'), ('disruption', '災害等の回復'), ('residual', '残差')]
tabs = {p: [dict(title=f'2027→{y}年度', head=['版'] + [c[1] for c in sc],
                 rows=[[vn[v]] + [fm(row[k]) for k, _ in sc] for v in vn for _, row in sup[(sup.version == v) & (sup.policy == p) & (sup.to == y)].iterrows()])
            for y in (2035, 2056, 2075)] for p in ('SQ', 'F', 'N3')}
sections.append(dict(type='table', title='能力が下がる理由（供給側）', tables=tabs))
rk = [('real_gdp', '実質GDP'), ('consumption_real', '実質消費'), ('firm_investment_real', '実質企業投資'), ('gov_orders', '政府の実需'),
      ('exports_real', '実質輸出'), ('imports_real', '実質輸入'), ('price_level', '物価水準'), ('capacity', '生産能力'), ('household_income_real', '実質可処分所得'), ('desired_over_capacity', '需要／能力')]
tabs = {}
cond = dict(tight='逼迫（通常の能力）', slack='余剰能力（能力1.4倍・診断）')
for p in ('SQ', 'F', 'N3'):
    out = []
    for shock, label in (('ORDER', '政府投資予算 +1兆円'), ('INCOME', '家計給付 +1兆円')):
        for v, vl in (('PRIOR', '先行'), ('BOTH', '今回・両方')):
            for c in ('tight', 'slack'):
                g = r[(r.version == v) & (r.condition == c) & (r.shock == shock) & (r.policy == p)].set_index('year')
                if not len(g):
                    continue
                base = ' / '.join(f'{g.at[y, "base_desired_over_capacity"]:.3f}' for y in (2035, 2045))
                out.append(dict(title=f'{label}：{vl}・{cond[c]}（対照の需要／能力 2035・2045年度 {base}）', head=['指標', '当年', '1年後', '5年後', '10年後'],
                                rows=[[n] + [fm(g.at[y, k]) for y in (2035, 2036, 2040, 2045)] for k, n in rk]))
    tabs[p] = out
sections.append(dict(type='table', title='2035年度に1回だけ追加した場合（対照との差、兆円・研究条件）', note='能力1.4倍は余力がある場合の反応を見る診断専用で、現実の想定ではありません。N3の先行版の応答はこの表にありません。', tables=tabs))
warn = (H / 'code/warn.txt').read_text().strip()
payload = json.dumps(dict(series=series, sections=sections), ensure_ascii=False, separators=(',', ':'), allow_nan=False)
page = (H / 'code/page2.html').read_text().replace('__DATA__', payload).replace('__WARN__', warn)
(H / 'd/Comparison.html').write_text(page)
print('page', len(page))
