#!/usr/bin/env python3
"""tables_m26h.py <results> <Comparison.md>: Markdown tables from the CSVs written by compare_m26h.py."""
import csv
import sys
from pathlib import Path

res, out = Path(sys.argv[1]), Path(sys.argv[2])
read = lambda n: list(csv.DictReader(open(res / n)))
L = {r['run']: r for r in read('Levels.csv')}
CASES = ['%s_%s_%s' % (a, b, c) for a in ('DF', 'DFC') for b in ('M05', 'ZERO') for c in ('SQ', 'F', 'N3')]
NAME = dict(DF='複合', DFC='平穏', M05='−0.5%', ZERO='0%')
RUNS = ('R', 'C', 'K', 'CK', 'CKSL')


def label(c):
    a, b, p = c.split('_')
    return '%s %s %s' % (p, NAME[a], NAME[b])


def num(v, digits, scale=1.0):
    return '—' if v in ('', None) else '{:,.{}f}'.format(float(v) * scale, digits)


def table(head, rows):
    return ['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)] + ['| ' + ' | '.join(r) + ' |' for r in rows] + ['']


lines = ['# M-26h 比較表', '',
         '研究版の値で、正式値ではない。金額は兆円。物価水準はモデル内の単位（2026年度＝600/580）。累計は2027〜2055年度の29年。',
         '',
         '- R：研究基準（κ=0.08）　- C：R＋TAXREAL＋DEFLHIST', '- K：R で κ=0.26　- CK：C で κ=0.26（代表候補）',
         '- CKSL：CK＋遊休側の価格反応を 0.26 に対称化（感度）', '']
METRICS = [('固定価格実質GDP　2055', 'real_gdp_2055', 1, 1), ('固定価格実質GDP　累計', 'real_gdp_sum', 0, 1),
           ('投資財価格調整後の実質GDP　累計', 'real_gdp_invprice_sum', 0, 1), ('名目GDP　2055', 'nominal_gdp_2055', 0, 1),
           ('基調物価の上昇率　29年平均（％）', 'inflation_core_mean', 2, 100), ('基調物価水準　2055', 'price_core_2055', 3, 1),
           ('消費者物価水準　2055', 'consumption_price_2055', 3, 1), ('投資財物価水準　2055', 'investment_price_2055', 3, 1),
           ('希望需要量　2055', 'demand_desired_2055', 1, 1), ('実現需要（固定価格GDP）累計', 'real_gdp_sum', 0, 1),
           ('未充足需要　累計', 'demand_unmet_sum', 0, 1), ('超過需要の比率　29年平均（％）', 'excess_demand_ratio_mean', 2, 100),
           ('実質可処分所得　累計', 'household_disposable_real_sum', 0, 1),
           ('1人当たり実質賃金　2055（万円）', 'real_wage_per_worker_man_yen_2055', 1, 1),
           ('実質家計消費　累計', 'market_consumption_sum', 0, 1),
           ('実質営業余剰　累計', 'corporate_operating_surplus_real_sum', 0, 1),
           ('投資の希望　累計', 'investment_wanted_sum', 0, 1), ('投資の納入　累計', 'investment_delivered_real_sum', 0, 1),
           ('拡張投資の希望　累計', 'investment_expansion_wanted_sum', 1, 1), ('発注残　2055', 'backlog_carried_2055', 2, 1),
           ('生産資本　2055', 'productive_capital_2055', 0, 1), ('供給能力　2055', 'capacity_2055', 1, 1),
           ('企業の借入申請　累計', 'credit_request_nfc_sum', 2, 1), ('企業の借入実行　累計', 'credit_executed_nfc_sum', 2, 1),
           ('政府債務　2055', 'government_debt_2055', 0, 1), ('政府債務／名目GDP　2055（倍）', 'government_debt_ratio_2055', 2, 1)]
lines += ['## 1. 12ケースの水準', '']
for title, key, d, s in METRICS:
    lines += ['### ' + title, '']
    lines += table(['ケース'] + list(RUNS), [[label(c)] + [num(L[r + '_' + c][key], d, s) for r in RUNS] for c in CASES])
P = {(r['scenario'], r['case']): r for r in read('Policy_minus_SQ.csv')}
lines += ['## 2. 対SQ差', '']
for title, key, d, s in METRICS:
    if key.startswith('credit'):
        continue
    lines += ['### ' + title + '　対SQ差', '']
    lines += table(['ケース'] + list(RUNS), [[label(c)] + [num(P[r, c][key], d if d else 0, s) for r in RUNS]
                                           for c in CASES if not c.endswith('_SQ')])
V = read('Variant_minus_Reference.csv')
SHOW = [('実質GDP累計', 'real_gdp_sum', 1, 1), ('実質GDP 2055', 'real_gdp_2055', 2, 1), ('物価上昇率平均pt', 'inflation_core_mean', 2, 100),
        ('未充足累計', 'demand_unmet_sum', 1, 1), ('実質消費累計', 'market_consumption_sum', 1, 1),
        ('供給能力2055', 'capacity_2055', 2, 1), ('債務比2055', 'government_debt_ratio_2055', 3, 1)]
lines += ['## 3. 代表3ケースの限定感度と単独ショック（基準との差）', '',
          'K04/K17/K35：R で κ=0.04/0.17/0.35。CWE・CKWE：賃金が前年の物価を見込む。CKGn：政府の配分なし。CKGa：社会保障現物も配分。',
          'CKXp：輸出を先に充足。CKB0：発注残の繰越なし。CKEx：期待需要の切替。KQ5：消費数量の価格弾力性0.5（Kに対して）。',
          '接尾 VT（消費税＋1pt）・CS（費用＋2%）・WG（賃金＋2%）・DM（需要＋5兆円、2030年度以降）・TF（生産性＋1%）。', '']
for c in ('DF_M05_SQ', 'DF_M05_F', 'DF_ZERO_N3'):
    lines += ['### ' + label(c), '']
    lines += table(['変種−基準'] + [t for t, *_ in SHOW],
                   [['%s−%s' % (r['variant'], r['reference'])] + [num(r[k], d, s) for _, k, d, s in SHOW]
                    for r in V if r['case'] == c])
lines += ['`—` や行がないものは未実行または停止。CKVT（複合 −0.5% SQ）は停止（Issue m26-i064）。', '', '## 4. 相互作用', '']
lines += table(['ケース', '組合せ'] + [t for t, *_ in SHOW],
               [[label(r['case']), r['term']] + [num(r[k], d, s) for _, k, d, s in SHOW] for r in read('Interaction.csv')])
out.write_text('\n'.join(lines) + '\n', encoding='utf-8')
print(out, len(lines))
