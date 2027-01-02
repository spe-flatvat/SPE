#!/usr/bin/env python3
"""shock_table.py <results dir> <out.md>: compact comparison of the single-shock responses."""
import csv
import sys
from pathlib import Path

R = list(csv.DictReader(open(Path(sys.argv[1]) / 'Shock_Response_Summary.csv')))
V = {(r['generation'], r['shock'], r['case'], r['measure']): r for r in R}
NAMES = [('TFP', '技術水準+1%（2030年度から継続）'), ('ORDER', '企業の拡張発注+5兆円（実質、2030年度のみ）'),
         ('GOV', '政府の固定資本発注+5兆円（名目、2030年度のみ）'), ('WAGE', '雇用者報酬+1%（2030年度から継続）'),
         ('CASH', '企業の自己投資資金×0.5（2030年度から継続）'), ('TFPORDER', 'TFPとORDERを同時')]
CASES = ['DF_M05_SQ', 'DF_M05_F', 'DF_M05_N3', 'DF_ZERO_SQ', 'DF_ZERO_N3', 'DFC_M05_SQ']
out = ['# M-26l 単独ショックの診断比較表', '',
       'Status：研究診断。政策効果ではありません。各値は「同じ世代・同じケースの固定原本」との差で、実質・兆円（固定価格）です。2027〜2029年度の差は全実行でゼロです。', '',
       'R＝現行研究基準、P＝M-26j 暫定統合。DF＝複合、DFC＝平穏、M05＝非労働成長率 −0.5%、ZERO＝0%。', '']
for shock, title in NAMES:
    out += ['## ' + title, '',
            '|ケース|世代|実質GDP 2030|2031|2035|2055|累計2030–55|生産資本2055|企業納入投資 累計|消費 累計|',
            '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for case in CASES:
        for g in 'RP':
            if (g, shock, case, 'real_gdp') not in V:
                continue
            v = lambda m, k: float(V[g, shock, case, m][k])
            z = lambda x, d: format(0.0 if abs(x) < 0.5 * 10 ** -d else x, '+.%df' % d)
            out.append('|' + '|'.join([case, g] + [z(v('real_gdp', k), 2) for k in ('d2030', 'd2031', 'd2035', 'd2055')]
                       + [z(v('real_gdp', 'cumulative_2030_2055'), 1), z(v('productive_capital_open', 'd2055'), 2),
                          z(v('business_invest_delivered', 'cumulative_2030_2055'), 1),
                          z(v('market_consumption_volume', 'cumulative_2030_2055'), 1)]) + '|')
    out.append('')
Path(sys.argv[2]).write_text('\n'.join(out), encoding='utf-8')
print(len(out))
