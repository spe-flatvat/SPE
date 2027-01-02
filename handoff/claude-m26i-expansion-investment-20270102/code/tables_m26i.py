#!/usr/bin/env python3
"""tables_m26i.py <results dir> <out Comparison.md>: Markdown tables written from the result CSVs only."""
import csv
import sys
from pathlib import Path

res, out = Path(sys.argv[1]), Path(sys.argv[2])


def read(n):
    return list(csv.DictReader(open(res / (n + '.csv'))))


L = {r['run']: r for r in read('Levels')}
CASES = ['%s_%s_%s' % (a, b, c) for a in ('DF', 'DFC') for b in ('M05', 'ZERO') for c in ('SQ', 'F', 'N3')]
REPS = ('DF_M05_SQ', 'DF_M05_F', 'DF_ZERO_N3')


def name(c):
    e, g, p = c.split('_')
    return '%s %s %s' % (p, '複合' if e == 'DF' else '平穏', '−0.5%' if g == 'M05' else '0%')


def v(x, d=1):
    return '—' if x in (None, '', 'nan') else ('{:,.%df}' % d).format(float(x))


def table(head, rows):
    return ['|' + '|'.join(head) + '|', '|' + '---|' * len(head)] + ['|' + '|'.join(r) + '|' for r in rows] + ['']


def pair(title, cols, note=''):
    rows = []
    for c in CASES:
        rows.append([name(c)] + ['%s → %s' % (v(L['CK_' + c][k], d), v(L['M_' + c][k], d)) for _, k, d in cols])
    return ['## ' + title, ''] + ([note, ''] if note else []) + table(['ケース'] + [h for h, _, _ in cols], rows)


md = ['# M-26i 比較表（研究値。正式値ではありません）', '',
      '各欄は「CK（M-26h 代表候補）→ M（CK＋供給枠の定義修正＋実質使用者費用 0.25）」。単位は兆円（固定価格・実質）。累計は2027〜2055年度。'
      '年次系列は `results/Annual.csv`、全指標は `results/Levels.csv`、対SQ差は `results/Policy_minus_SQ.csv` にあります。', '']
md += pair('GDPと物価', [('名目GDP 2055', 'nominal_gdp_2055', 0), ('実質GDP 2055', 'real_gdp_2055', 1),
                     ('実質GDP 累計', 'real_gdp_sum', 0), ('投資財価格調整 2055（参考）', 'real_gdp_invprice_2055', 1),
                     ('GDPデフレーター 2055', 'gdp_deflator_2055', 3)])
md += pair('需要（累計）', [('希望', 'demand_desired_sum', 0), ('実現', 'demand_realized_sum', 0), ('未充足', 'demand_unmet_sum', 0),
                     ('消費', 'market_consumption_sum', 0), ('実質可処分所得', 'household_disposable_real_sum', 0)])
md += pair('投資と資本（累計・2055年度末）', [('更新希望 累計', 'replacement_wanted_sum', 0), ('拡張希望 累計', 'expansion_wanted_sum', 1),
                                   ('拡張のある年数', 'years_with_expansion', 0), ('納入 累計', 'investment_delivered_real_sum', 0),
                                   ('発注残 2055', 'backlog_carried_2055', 1), ('生産資本 2055', 'productive_capital_2055', 0),
                                   ('供給能力 2055', 'capacity_2055', 1)])
md += pair('収益・信用・債務・金利', [('営業余剰(実質) 累計', 'operating_surplus_real_sum', 0), ('収益係数 平均', 'return_factor_mean', 2),
                              ('企業借入 申請', 'credit_request_nfc_sum', 1), ('承認', 'credit_approved_nfc_sum', 1),
                              ('実行', 'credit_executed_nfc_sum', 1), ('政府債務/GDP 2055', 'government_debt_ratio_2055', 2),
                              ('実質貸出金利 平均', 'real_loan_rate_mean', 4)],
           '収益係数は、前年の実現収益率を開始時の基準で割り 0〜1 に丸めた値（需要側の増分にかかる）。')

md += ['## 対SQ差（実質GDP・消費、累計）', '']
P = {(r['scenario'], r['case']): r for r in read('Policy_minus_SQ')}
rows = [[name(c)] + ['%s → %s' % (v(P['CK', c][k], d), v(P['M', c][k], d)) for k, d in
                     (('real_gdp_2055', 1), ('real_gdp_sum', 0), ('market_consumption_sum', 0),
                      ('household_disposable_real_sum', 0), ('capacity_2055', 1))] for c in CASES if not c.endswith('SQ')]
md += table(['ケース', '実質GDP 2055', '実質GDP 累計', '消費 累計', '実質可処分所得 累計', '供給能力 2055'], rows)

LABEL = [('W', 'CK', '供給枠の修正のみ'), ('M', 'W', '使用者費用 0.25'), ('U50', 'W', '使用者費用 0.5'), ('U100', 'W', '使用者費用 1.0'),
         ('AF', 'M', '発注を先に満たす'), ('AFW', 'W', '発注を先に満たす（使用者費用なし）'), ('SYMALL', 'M', '社会保障の支出も按分'),
         ('GOV', 'M', '政府需要を全額優先'), ('REPL', 'M', '更新投資を消費より優先'), ('SIG0', 'M', '資本財の相対価格を無視'),
         ('K70', 'M', '超過の上乗せ 0.7'), ('DES', 'M', '希望量から期待需要'), ('EXP', 'M', '期待成長の平滑化'),
         ('MVT', 'M', '消費税＋1pt'), ('MCS', 'M', '費用ショック 2%'), ('MWG', 'M', '賃金ショック 2%'), ('MDM', 'M', '所得給付 5兆円'),
         ('MTF', 'M', '生産性 1%'), ('WVT', 'W', '消費税＋1pt（使用者費用なし）')]
V = {(r['variant'], r['case']): r for r in read('Variant_minus_Reference')}
for c in REPS:
    md += ['## 感度・単独ショック：' + name(c) + '（比較相手との差）', '']
    rows = []
    for tag, ref, jp in LABEL:
        r = V.get((tag, c))
        if r:
            rows.append(['%s（対 %s）' % (jp, ref)] + [v(r[k], d) for k, d in
                        (('real_gdp_2055', 1), ('real_gdp_sum', 0), ('market_consumption_sum', 0), ('expansion_wanted_sum', 0),
                         ('productive_capital_2055', 0), ('demand_unmet_sum', 0), ('credit_executed_nfc_sum', 1))])
    md += table(['内容', '実質GDP 2055', '実質GDP 累計', '消費 累計', '拡張希望 累計', '資本 2055', '未充足 累計', '借入実行'], rows)

md += ['## 相互作用（二重差分）', '', '`m26i_x_shock_*` は、同じショックへの反応が M と CK でどれだけ違うかです。', '']
rows = [[r['term'], name(r['case'])] + [v(r[k], 2) for k in ('real_gdp_2055', 'real_gdp_sum', 'market_consumption_sum',
                                                            'expansion_wanted_sum')] for r in read('Interaction')]
md += table(['項', 'ケース', '実質GDP 2055', '実質GDP 累計', '消費 累計', '拡張希望 累計'], rows)
out.write_text('\n'.join(md))
print(len(md), 'lines')
