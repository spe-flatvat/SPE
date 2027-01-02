#!/usr/bin/env python3
"""tables_m26g.py <results dir> <Comparison.md>: markdown tables from the recomputed CSVs."""
import csv
import sys
from pathlib import Path

d, out = Path(sys.argv[1]), Path(sys.argv[2])


def rows(name):
    return list(csv.DictReader(open(d / name)))


L = {r['run']: r for r in rows('Levels.csv')}
V = {(r['case'], r['variant']): r for r in rows('Variant_minus_Reference.csv')}
I = {(r['case'], r['term']): r for r in rows('Interaction.csv')}
A = {(r['run'], int(r['year'])): r for r in rows('Annual.csv')}
NAME = {'DFC_ZERO': '平穏・0%', 'DFC_M05': '平穏・−0.5%', 'DF_ZERO': '複合・0%', 'DF_M05': '複合・−0.5%'}
CASES = [(s, p) for s in NAME for p in ('SQ', 'F', 'N3')]


def fm(v, n=1):
    return f'{0.0:,.{n}f}' if abs(v) < 0.5 * 10 ** -n else f'{v:+,.{n}f}'


def pl(v, n=1):
    return f'{v:,.{n}f}'


text = ['# M-26g 比較表', '',
        '単位は兆円。累計は2027〜2055年度のフローの合計で、ストックは合計しない。',
        'R＝研究基準(M-26fの裁定後)、C＝候補(R＋TAXREAL＋DEFLHIST)。平穏・複合は災害等の有無、0%・−0.5%は非労働成長率。',
        '実質GDPは2026年価格の固定価格(消費税の価格差を除く)。実質の可処分所得・賃金は消費者物価(税込)で実質化。',
        '従来定義(GDPから消費税分を除かず、税抜物価で割る)は末尾の表に併記。', '']


def table(title, key, n=1, scale=1.0):
    text.extend(['## ' + title, '', '| 条件 | 政策 | R | C | C−R |', '|---|---|---:|---:|---:|'])
    for s, p in CASES:
        a, b = float(L[f'R_{s}_{p}'][key]) * scale, float(L[f'C_{s}_{p}'][key]) * scale
        text.append(f'| {NAME[s]} | {p} | {pl(a, n)} | {pl(b, n)} | {fm(b - a, n)} |')
    text.append('')


for title, key, n in (
        ('実質GDP 累計', 'real_gdp_sum', 1), ('実質GDP 2055年度', 'real_gdp_2055', 1), ('名目GDP 累計', 'nominal_gdp_sum', 1),
        ('名目GDP 2055年度', 'nominal_gdp_2055', 1), ('GDPデフレーター(税込) 2055年度', 'gdp_deflator_2055', 3),
        ('消費者物価(税込、2026年度=約1.03) 2055年度', 'consumption_price_2055', 3),
        ('名目の家計可処分所得 累計', 'nominal_household_disposable_sum', 1),
        ('実質の家計可処分所得 累計', 'household_disposable_real_sum', 1), ('市場消費(固定価格) 累計', 'market_consumption_sum', 1),
        ('名目賃金総額 累計', 'nominal_compensation_sum', 1), ('1人当たり実質賃金 2055年度(万円)', 'real_wage_per_worker_man_yen_2055', 1),
        ('労働分配率 2055年度', 'labour_share_2055', 3), ('企業の営業余剰(実質) 累計', 'corporate_operating_surplus_real_sum', 1),
        ('企業の投資発注(実質) 累計', 'investment_placed_real_sum', 1), ('企業の納入投資(実質) 累計', 'investment_delivered_real_sum', 1),
        ('発注残 2055年度', 'backlog_carried_2055', 2), ('生産的資本 2055年度', 'productive_capital_2055', 1),
        ('供給力 2055年度', 'capacity_2055', 1), ('未充足需要(実質) 累計', 'unmet_demand_real_sum', 1),
        ('家計預金 2055年度', 'household_deposits_2055', 1), ('企業の借入申請 累計', 'credit_request_nfc_sum', 2),
        ('企業の借入実行 累計', 'credit_executed_nfc_sum', 2), ('政府税収 累計', 'government_tax_sum', 1),
        ('政府債務 2055年度', 'government_debt_2055', 1)):
    table(title, key, n)


def versus(title, keys, heads):
    text.extend(['## ' + title, '', '| 条件 | 政策 | ' + ' | '.join(h + x for h in heads for x in (' R', ' C')) + ' |',
                 '|---|---|' + '---:|' * (2 * len(keys))])
    for s, p in CASES:
        if p == 'SQ':
            continue
        vals = [fm(float(L[f'{r}_{s}_{p}'][k]) - float(L[f'{r}_{s}_SQ'][k])) for k in keys for r in 'RC']
        text.append(f'| {NAME[s]} | {p} | ' + ' | '.join(vals) + ' |')
    text.append('')


versus('政策−SQ(累計と2055年度)', ('real_gdp_sum', 'market_consumption_sum', 'household_disposable_real_sum', 'government_debt_2055'),
       ('GDP', '消費', '所得', '債務'))


def order(run, s, key):
    v = {p: float(L[f'{run}_{s}_{p}'][key]) for p in ('SQ', 'F', 'N3')}
    return ' ＞ '.join(sorted(v, key=v.get, reverse=True))


text.extend(['## 実質化の定義による順位(累計)', '', '| 条件 | 指標 | 固定価格・消費者物価 R | 固定価格・消費者物価 C | 従来定義 R | 従来定義 C |',
             '|---|---|---|---|---|---|'])
for s in NAME:
    for label, new, old in (('実質GDP', 'real_gdp_sum', 'real_gdp_engine_sum'),
                            ('実質可処分所得', 'household_disposable_real_sum', 'household_disposable_real_core_sum')):
        text.append(f'| {NAME[s]} | {label} | {order("R", s, new)} | {order("C", s, new)} | {order("R", s, old)} | {order("C", s, old)} |')
text.append('')
versus('従来定義の政策−SQ(累計)', ('real_gdp_engine_sum', 'household_disposable_real_core_sum'), ('GDP', '所得'))

text.extend(['## 単独・感度(累計の差、代表3ケース)', '',
             '| ケース | 変更(基準) | 実質GDP | 市場消費 | 営業余剰 | 納入投資 | 政府債務2055 | 未充足需要 |', '|---|---|---:|---:|---:|---:|---:|---:|'])
LABEL = {'C': '候補(R)', 'Tr': 'TAXREALのみ(R)', 'Dh': 'DEFLHISTのみ(R)', 'Nb': 'NOMINAL_BUDGET(R)', 'Pa': 'PARTIAL_05(R)',
         'Pk': '物価感応度0.26(R)', 'PkC': '候補＋0.26(R＋0.26)', 'Cw': '賃金接続(C)'}
for c in ('DF_M05_SQ', 'DF_M05_F', 'DF_ZERO_N3'):
    for v, label in LABEL.items():
        if (c, v) in V:
            r = V[c, v]
            text.append(f'| {c} | {label} | ' + ' | '.join(fm(float(r[k])) for k in (
                'real_gdp_sum', 'market_consumption_sum', 'corporate_operating_surplus_real_sum', 'investment_delivered_real_sum',
                'government_debt_2055', 'unmet_demand_real_sum')) + ' |')
text.append('')

text.extend(['## 単独診断ショックの伝播(自基準からの%、2030・2031・2032年度)', '',
             '2030年度から。税＝消費税率+1ポイント、費用＝2030年度の物価を+2%押し上げる外部ショック、賃金＝賃金総額+2%、'
             '需要＝家計の実質所得+5兆円、生産性＝技術水準+1%。いずれも診断用で政策ではない。', '',
             '| ケース | ショック | 規則 | 市場消費 | 実質GDP | 消費者物価 | 営業余剰 | 実質賃金 | 納入投資 |',
             '|---|---|---|---|---|---|---|---|---|'])
for c in ('DF_M05_SQ', 'DF_ZERO_N3'):
    for s, label in (('VT', '税'), ('CS', '費用'), ('WG', '賃金'), ('DM', '需要'), ('TF', '生産性')):
        for run in 'RC':
            cells = []
            for k in ('market_consumption', 'real_gdp', 'consumption_price', 'corporate_operating_surplus_real',
                      'real_wage_per_worker_man_yen', 'investment_delivered_real'):
                cells.append(' / '.join(fm(100 * (float(A[run + s + '_' + c, y][k]) / float(A[run + '_' + c, y][k]) - 1), 2)
                                        for y in (2030, 2031, 2032)))
            text.append(f'| {c} | {label} | {run} | ' + ' | '.join(cells) + ' |')
text.append('')

text.extend(['## 単独と統合の差(相互作用、累計)', '', '| ケース | 組合せ | 実質GDP | 市場消費 | 営業余剰 | 政府債務2055 |', '|---|---|---:|---:|---:|---:|'])
TERM = {'taxreal_x_deflhist': 'TAXREAL×DEFLHIST', 'switches_x_price_coefficient': '候補×物価感応度0.26',
        'switches_x_shock_VT': '候補×税', 'switches_x_shock_CS': '候補×費用', 'switches_x_shock_WG': '候補×賃金',
        'switches_x_shock_DM': '候補×需要', 'switches_x_shock_TF': '候補×生産性'}
for c in ('DF_M05_SQ', 'DF_M05_F', 'DF_ZERO_N3'):
    for t, label in TERM.items():
        if (c, t) in I:
            r = I[c, t]
            text.append(f'| {c} | {label} | ' + ' | '.join(fm(float(r[k])) for k in (
                'real_gdp_sum', 'market_consumption_sum', 'corporate_operating_surplus_real_sum', 'government_debt_2055')) + ' |')
text.extend(['', '年次の全系列は `results/Annual.csv`、ショックの年次差は `results/Shock_Deviation_Annual.csv`、入力先への到達は `results/Shock_Reached.csv`。', ''])
out.write_text('\n'.join(text), encoding='utf-8')
print('written', len(text))
