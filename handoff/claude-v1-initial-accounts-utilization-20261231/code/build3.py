"""Self-contained comparison page from out/*.csv (template page2.html).  -> d/Comparison.html"""
import json
from pathlib import Path
import numpy as np, pandas as pd

H = Path('/home/claude/h12'); O = H / 'out'; R = H / 'st4/runs'
a = pd.read_csv(O / 'Annual.csv'); base = pd.read_csv(O / 'Base_2026.csv'); con = pd.read_csv(O / 'Connection_2026_2027.csv')
sup = pd.read_csv(O / 'Supply_Decomposition.csv'); diag = pd.read_csv(O / 'Diagnostics.csv'); inv = pd.read_csv(O / 'Investment_and_Unfilled.csv')
M = [('real_gdp', '実質GDP'), ('nominal_gdp', '名目GDP'), ('real_gdp_per_capita_man_yen', '一人当たり実質GDP（万円）'), ('consumption_real', '実質消費'),
     ('disposable_income', '可処分所得（名目）'), ('disposable_income_real', '可処分所得（実質）'), ('capacity', '生産能力'), ('utilization_pct', '稼働率（%）'),
     ('desired_over_capacity', '希望需要／能力（倍）'), ('desired_real', '希望需要（実質）'), ('gov_demand_real', '政府の実需'), ('exports_real', '実質輸出'),
     ('imports_real', '実質輸入'), ('firm_investment_real', '実質企業投資'), ('formation_real', '実質の資本形成（全部門）'),
     ('depreciation_real', '実質の減耗'), ('capital_close', '実質資本'), ('capital_price_over_price', '資本財価格／物価（倍）'),
     ('operating_surplus_net', '営業余剰（純・名目）'), ('nfc_surplus_net', '非金融法人の営業余剰（名目）'), ('borrow_executed', '企業向け貸出実行'),
     ('nfc_operating_cash', '企業の営業資金'), ('nfc_arrears', '企業の延滞残高'), ('export_claim', '輸出未収残高（名目）'),
     ('export_claim_over_gdp_pct', '輸出未収／名目GDP（%）'), ('price_level', '物価水準'), ('government_debt_ratio_pct', '政府債務／名目GDP（%）')]
series = {}
clean = lambda x: None if x is None or pd.isna(x) or not np.isfinite(float(x)) else round(float(x), 4)
for (p, v), g in a.groupby(['policy', 'version']):
    g = g.set_index('year')
    series.setdefault(p, {})[v] = {k: [clean(g[k].get(y)) for y in range(2026, 2076)] for k, _ in M}

ITEMS = [('household', '家計（市場・帰属家賃・非営利）'), ('gov', '政府（消費・投資）'), ('firm', '企業投資'), ('housing', '住宅・非営利投資'),
         ('exports', '輸出'), ('imports', '輸入（控除）')]
for p, run in (('SQ', 'X_C_SQ'), ('F', 'X_C_F2'), ('N3', 'X_C_N3')):
    k = pd.read_csv(R / run / 'Kernel_ON_Annual.csv').set_index('year')
    vals = {n: [None] for n, _ in ITEMS}
    for y in range(2027, 2076):
        r = k.loc[y]; P = r.defl
        z = lambda n: float(r[n]) if n in r and r[n] == r[n] else 0.0
        cap = r.capacity * P
        it = dict(household=r.HH_market_consumption + z('RAT_unrealised_C_hh') + z('owner_service') + r.C_npish,
                  gov=r.G_cash + r.G_noncash_cfc + r.I_gg, firm=r.I_firm + z('RAT_unrealised_I_firm'),
                  housing=r.HH_housing_inv + z('RAT_unrealised_I_hh') + r.I_npish, exports=r.X + z('RAT_unrealised_X'),
                  imports=-(r.M + z('capital_import_share') * (z('RAT_unrealised_C_hh') + z('RAT_unrealised_I_hh')
                                                             + z('RAT_unrealised_I_firm') + z('RAT_unrealised_X'))))
        for n, _ in ITEMS:
            vals[n].append(clean(it[n] / cap))
    for n, _ in ITEMS:
        series[p]['dem_' + n] = {'demand_ratio': vals[n]}

VERS = [('OFF', '前回統合版'), ('INITIAL', '固定行の再構成'), ('LIMITED', '再構成＋投資目標の修正')]
pick = lambda *ks: [x for x in M if x[0] in ks]
T = pick('real_gdp', 'capacity', 'desired_over_capacity', 'utilization_pct', 'consumption_real', 'real_gdp_per_capita_man_yen', 'capital_close')
sections = [
    dict(id='main', type='series', title='改善前後の比較（主な指標）', versions=VERS, table=T, years=[2035, 2056, 2075],
         charts=pick('real_gdp', 'nominal_gdp', 'real_gdp_per_capita_man_yen', 'consumption_real', 'disposable_income_real', 'disposable_income',
                     'capacity', 'utilization_pct', 'desired_over_capacity', 'desired_real'),
         note='30年は2027〜2056年度、50年は2027〜2075年度です。2026年度は固定行です。'),
    dict(id='cap', type='series', title='資本形成・営業余剰・信用・輸出未収', versions=VERS, table=pick('firm_investment_real', 'capital_close', 'operating_surplus_net', 'export_claim_over_gdp_pct'),
         years=[2035, 2056, 2075],
         charts=pick('firm_investment_real', 'formation_real', 'depreciation_real', 'capital_close', 'capital_price_over_price', 'gov_demand_real',
                     'exports_real', 'imports_real', 'operating_surplus_net', 'nfc_surplus_net', 'borrow_executed', 'nfc_operating_cash', 'nfc_arrears',
                     'export_claim', 'export_claim_over_gdp_pct', 'price_level', 'government_debt_ratio_pct')),
    dict(id='dem', type='series', title='希望需要の内訳（能力比・修正後）', versions=[('dem_' + n, t) for n, t in ITEMS],
         table=[('demand_ratio', '能力比')], years=[2027, 2040, 2075], charts=[('demand_ratio', '需要項目／生産能力（倍）')],
         note='6項目と小さな価格差の合計が希望需要／能力です。輸入は控除なので負の値です。'),
]
f1 = lambda v: '—' if pd.isna(v) else f'{v:,.1f}'
f3 = lambda v: '—' if pd.isna(v) else f'{v:.3f}'
base_tabs = []
for grp in ['支出', '所得', '家計', '資金過不足', '未同定']:
    g = base[base.group == grp]
    base_tabs.append(dict(title=grp, head=['項目', '公式FY2024比率×600', '再構成前', '再構成後'],
                          rows=[[r['item'], f1(r.official_scaled), f1(r.model_before), f1(r.model_after)] for _, r in g.iterrows()]))
sections.append(dict(type='table', title='2026年度固定行の再構成（兆円・名目）', note='公式値はFY2024のSNA比率をモデルの名目GDP600兆円に当てたもので、2026年度の実績ではありません。資金過不足の未同定部門と決済中継勘定は残っています。', tables=dict(all=base_tabs)))
names = dict(HH_consumption='家計消費', C_npish='非営利消費', G_cash='政府消費（減耗除く）', G_noncash_cfc='政府の減耗', HH_housing_inv='住宅投資', I_firm='企業投資',
             I_gg='公共投資', I_npish='非営利投資', X='輸出', M='輸入', cfc_model_nominal='固定資本減耗', os_nfc='非金融法人の営業余剰', os_fin='金融の営業余剰',
             HH_disposable='可処分所得', gdp_nominal='名目GDP', real_gdp='実質GDP', capacity='生産能力', desired_volume='希望需要')
cb = con[con.version == 'before'].set_index('item'); ca = con[con.version == 'after'].set_index('item')
sections.append(dict(type='table', title='固定行と2027年度の接続（SQ）', note='政府消費は2027年度に財政モジュールの値へ切り替わり、約17%増えます。この段差は残しています。',
                     tables=dict(all=[dict(title='', head=['項目', '前・2026', '前・2027', '後・2026', '後・2027'],
                                           rows=[[t, f1(cb.at[k, 'y2026']), f1(cb.at[k, 'y2027']), f1(ca.at[k, 'y2026']), f1(ca.at[k, 'y2027'])] for k, t in names.items()])])))
sections.append(dict(type='table', title='超過需要の切り分け（SQ・一つずつ変更した診断）', note='診断は原因を測るためのもので、修正案ではありません。値は希望需要／能力です。',
                     tables=dict(all=[dict(title='', head=['条件', '2027', '2032', '2040', '2050', '2075', '2030-50平均', '2051-75平均', '能力2075'],
                                           rows=[[r.label, f3(r.dc_2027), f3(r.dc_2032), f3(r.dc_2040), f3(r.dc_2050), f3(r.dc_2075), f3(r.dc_mean_2030_2050),
                                                  f3(r.dc_mean_2051_2075), f1(r.capacity_2075)] for r in diag.itertuples()])])))
vn = dict(VERS)
sc = [('total', '能力の対数変化'), ('labour', '労働'), ('technology', '技術'), ('capital', '資本'), ('disruption', '災害等の回復'), ('residual', '残差')]
sections.append(dict(type='table', title='能力が下がる理由（供給側）', tables={p: [dict(title=f'2027→{y}年度', head=['版'] + [c[1] for c in sc],
    rows=[[vn[v]] + [f3(row[k]) for k, _ in sc] for v in vn for _, row in sup[(sup.version == v) & (sup.policy == p) & (sup.to == y)].iterrows()])
    for y in (2035, 2056, 2075)] for p in ('SQ', 'F', 'N3')}))
sections.append(dict(type='table', title='企業投資の希望と実現（名目兆円）', tables={p: [dict(title=vn[v], head=['年度', '希望', '実現', '割当で未実現', '目標資本（実質）', '期首資本（実質）', '更新投資／減耗'],
    rows=[[str(r.year), f1(r.investment_wanted_nominal), f1(r.firm_investment_nominal), f1(r.unrealised_by_rationing), f1(r.target_capital), f1(r.capital_open),
           f3(r.replacement_over_depreciation)] for r in inv[(inv.version == v) & (inv.policy == p)].itertuples()]) for v in vn] for p in ('SQ', 'F', 'N3')}))
payload = json.dumps(dict(series=series, sections=sections), ensure_ascii=False, separators=(',', ':'), allow_nan=False)
page = (H / 'code/page2.html').read_text()
i = page.index('<p>条件：'); j = page.index('<div class="bar">')
page = (page[:i] + '<p>条件：非労働成長−0.5%・複合リスク・対日支払50%・R100。すべて研究計算で、正式結果ではありません。単位は兆円（実質値はモデル単位）。グラフをなぞると年度の値が出ます。凡例で線を隠せます。</p>\n'
        '<p><b>超過需要と稼働率100%は解消していません。限定修正の効果は小さく、政策の順位や効果の判断には使えません。</b></p>\n' + page[j:])
page = page.replace('SPE 資本財価格・初期需給 比較 2026–2075', 'SPE 基準年会計・稼働率 比較 2026–2075')
page = page.replace('資本財価格・投資デフレーター・初期需給の研究比較（2026–2075年度）', '基準年会計の再構成と恒常的な超過需要（2026–2075年度）')
page = page.replace('__DATA__', payload)
assert '__' + 'WARN__' not in page
(H / 'd').mkdir(exist_ok=True)
(H / 'd/Comparison.html').write_text(page)
print('page', len(page))
