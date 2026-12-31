"""Self-contained comparison page.  Run:  python3 -I -B build.py <out> <page.html> <Comparison.html>"""
import json
import sys
from pathlib import Path
import numpy as np, pandas as pd

O, TEMPLATE, DEST = (Path(a) for a in sys.argv[1:4])
a = pd.read_csv(O / 'Annual.csv'); S = pd.read_csv(O / 'Summary.csv'); B = pd.read_csv(O / 'Binding_Constraints.csv')
C = pd.read_csv(O / 'Firm_Capital_Cumulative.csv'); D = pd.read_csv(O / 'Capacity_Decomposition.csv'); G = pd.read_csv(O / 'Diagnostics.csv'); T = pd.read_csv(O / 'Target_Capital_Decomposition.csv')
M = dict(real_gdp='実質GDP', capacity='生産能力', desired_real='希望需要（実質）', executed_real='実行需要（実質）', desired_over_capacity='希望需要／能力（倍）',
         utilization_pct='稼働率（%）', consumption_real='家計の実質消費', disposable_income_real='実質可処分所得', real_gdp_per_capita_man_yen='一人当たり実質GDP（万円）',
         firm_investment_desired='企業投資の希望（実質）', firm_investment_real='企業投資の実行（実質）', firm_replacement='うち更新（減耗まで）',
         firm_net_addition='企業の純増投資（実行−減耗）', firm_depreciation='企業の減耗', firm_rationed='割当で削られた投資', firm_unfunded='資金・信用で削られた投資',
         depreciation_real='実質の減耗（全部門）', formation_real='実質の資本形成（全部門）', capital_close='実質資本', capital_target='企業の目標資本',
         return_factor='収益係数（0〜1）', demand_pressure='超過受注（実質）', operating_surplus_pct_gdp='純営業余剰／GDP（%）', wage_share_pct='雇用者報酬／GDP（%）',
         credit_requested_nfc='企業の借入申請', credit_executed_nfc='企業向け貸出実行', loans_nfc_close='企業向け貸出残高', nfc_arrears='企業の延滞残高', nfc_operating_cash='企業の営業資金', export_claim='輸出未収残高（名目）',
         export_claim_over_gdp_pct='輸出未収／名目GDP（%）', price_level='物価水準', nominal_gdp='名目GDP')
clean = lambda x: None if pd.isna(x) or not np.isfinite(float(x)) else round(float(x), 4)
VERS = [('BASE_m05', '基準 −0.5%'), ('FIX_m05', '限定修正 −0.5%'), ('BASE_z', '基準 0%'), ('FIX_z', '限定修正 0%')]
series = {}
for (p, v, g), t in a.groupby(['policy', 'version', 'growth']):
    t = t.set_index('year')
    series.setdefault(p, {})[f'{v}_{g}'] = {k: [clean(t[k].get(y)) for y in range(2027, 2076)] for k in M}
series['政策比較'] = {f'{p}|{v}': series[p][v] for p in ('SQ', 'F', 'N3') for v, _ in VERS}

pick = lambda *ks: [(k, M[k]) for k in ks]
tabs = ['SQ', 'F', 'N3']
sections = [
    dict(id='main', tabs=tabs, type='series', title='版と成長条件の比較', versions=VERS, years=[2056, 2075],
         table=pick('real_gdp', 'capacity', 'desired_over_capacity', 'utilization_pct', 'consumption_real', 'capital_close'),
         charts=pick('real_gdp', 'capacity', 'desired_real', 'executed_real', 'desired_over_capacity', 'utilization_pct', 'consumption_real',
                     'disposable_income_real', 'real_gdp_per_capita_man_yen', 'nominal_gdp', 'price_level'),
         note='30年は2027〜2056年度、長期は2027〜2075年度の49期です。0%は比較用の研究条件で、正式の既定値ではありません。'),
    dict(id='inv', tabs=tabs, type='series', title='投資から能力まで', versions=VERS, years=[2035, 2056, 2075],
         table=pick('firm_investment_desired', 'firm_investment_real', 'firm_depreciation', 'firm_net_addition', 'return_factor'),
         charts=pick('capital_target', 'capital_close', 'firm_investment_desired', 'firm_investment_real', 'firm_replacement', 'firm_net_addition',
                     'firm_rationed', 'firm_unfunded', 'formation_real', 'depreciation_real', 'demand_pressure', 'return_factor',
                     'operating_surplus_pct_gdp', 'wage_share_pct', 'credit_requested_nfc', 'credit_executed_nfc', 'loans_nfc_close', 'nfc_arrears', 'nfc_operating_cash',
                     'export_claim', 'export_claim_over_gdp_pct')),
]
for gid, v, title in (('cmpz', 'FIX_z', '政策比較（限定修正・0%）'), ('cmpm', 'FIX_m05', '政策比較（限定修正・−0.5%）'),
                      ('cmpbz', 'BASE_z', '政策比較（基準・0%）')):
    sections.append(dict(id=gid, tabs=['政策比較'], type='series', title=title, versions=[(f'{p}|{v}', p) for p in tabs], years=[2056, 2075],
                         table=pick('real_gdp', 'capacity', 'consumption_real', 'capital_close', 'desired_over_capacity'),
                         charts=pick('real_gdp', 'capacity', 'consumption_real', 'capital_close', 'firm_investment_real', 'desired_over_capacity')))
vn = dict(VERS)
f1 = lambda v: '—' if pd.isna(v) else f'{v:,.1f}'
f3 = lambda v: '—' if pd.isna(v) else f'{v:.3f}'
key = lambda r: vn[f'{r.version}_{r.growth}']
order = [n for _, n in VERS]


def tables(frame, head, fn, periods=('FY2027-2056', 'FY2027-2075'), extra=None):
    out = {}
    for p in tabs:
        out[p] = []
        for per in periods:
            rows = sorted(([key(r)] + fn(r) for r in frame[(frame.policy == p) & (frame.period == per)].itertuples()), key=lambda x: order.index(x[0]))
            out[p].append(dict(title={'FY2027-2056': '2027〜2056年度', 'FY2027-2075': '2027〜2075年度'}[per], head=['版'] + head, rows=rows))
    return out


sections.append(dict(type='table', tabs=tabs, title='期間の要約', tables=tables(S,
    ['実質GDP累計', '期末の実質GDP', '実質消費累計', '期末の能力', '期末の資本', '需要超過の年数', '稼働率100%の年数', '融資否認の年数', '企業投資ゼロの年数'],
    lambda r: [f1(r.real_gdp_sum), f1(r.real_gdp_end), f1(r.consumption_real_sum), f1(r.capacity_end), f1(r.capital_end), str(r.excess_years),
               str(r.full_utilization_years), str(r.credit_rejected_years), str(r.firm_investment_zero_years)])))
sections.append(dict(type='table', tabs=tabs, title='どの制約が働いているか（年数）', note='同じ年に複数の制約が働くことがあります。', tables=tables(B,
    ['目標資本が現有より小さい', '資金・信用で発注が減る', '割当で実行が減る', '収益係数が需要を抑える', '収益係数がゼロ', '融資否認'],
    lambda r: [str(r.target_below_current_capital), str(r.funding_or_credit_cuts_orders), str(r.rationing_cuts_delivery),
               str(r.return_gate_limits_demand_signal), str(r.return_factor_zero), str(r.credit_rejected)])))
sections.append(dict(type='table', tabs=tabs, title='企業の資本が増えない内訳（累計・実質）', note='純増＝（希望−減耗）−資金・信用で削減−割当で削減。', tables=tables(C,
    ['減耗', '希望投資', '実行投資', '希望−減耗', '資金・信用で削減', '割当で削減', '純増'],
    lambda r: [f1(r.depreciation), f1(r.desired), f1(r.delivered), f1(r.desired_minus_depreciation), f1(r.unfunded), f1(r.rationed), f1(r.net_addition)])))
dt = {}
for p in tabs:
    dt[p] = []
    for y in (2056, 2075):
        rows = sorted(([key(r), f3(r.total), f3(r.labour), f3(r.technology), f3(r.capital), f3(r.disruption), f'{r.capital_multiple_to_offset_labour:.2f}倍',
                        f'{r.capital_multiple_actual:.2f}倍'] for r in D[(D.policy == p) & (D.to == y)].itertuples()), key=lambda x: order.index(x[0]))
        dt[p].append(dict(title=f'2027→{y}年度', head=['版', '能力の対数変化', '労働', '非労働技術', '資本', '災害等の回復', '労働減を埋めるのに要る資本', '実際の資本'], rows=rows))
sections.append(dict(type='table', tabs=tabs, title='能力の寄与分解と資本深化', note='能力＝580×技術×稼働阻害×(資本/基準資本)^0.35×労働指数^0.65。出力との残差はゼロです。', tables=dt))
tt = {}
for p in tabs:
    tt[p] = []
    for y in (2056, 2075):
        rows = sorted(([key(r), f3(r.total), f3(r.labour), f3(r.capital_price), f3(r.technology), f3(r.residual)]
                       for r in T[(T.policy == p) & (T.to == y)].itertuples()), key=lambda x: order.index(x[0]))
        tt[p].append(dict(title=f'2027→{y}年度', head=['版', '目標資本の対数変化', '労働', '資本財の相対価格', '非労働技術', '残差'], rows=rows))
sections.append(dict(type='table', tabs=tabs, title='目標資本が下がる理由', note='資本費用から決まる長期の目標資本を分けたものです。資本財が物価より高くなると、目標の資本／産出比が下がります。', tables=tt))
gr = [[r.policy, r.label, f1(r.capacity_2056), f1(r.capacity_2075), f1(r.capital_2075), f1(r.consumption_sum), f3(r.desired_over_capacity_2075),
       f1(r.surplus_pct_2075), str(r.credit_rejected_years)] for r in G.itertuples()]
sections.append(dict(type='table', title='単独の診断（原因の切り分け）', note='診断は原因を測るためのもので、修正案ではありません。注記のないものは0%条件です。',
                     tables=dict(all=[dict(title='', head=['政策', '条件', '能力2056', '能力2075', '資本2075', '消費累計', '需要/能力2075', '営業余剰%2075', '融資否認年数'], rows=gr)])))
payload = json.dumps(dict(series=series, sections=sections), ensure_ascii=False, separators=(',', ':'), allow_nan=False)
page = TEMPLATE.read_text()
assert page.count('__DATA__') == 1
DEST.write_text(page.replace('__DATA__', payload))
print('page', len(payload))
