#!/usr/bin/env python3
"""tables_m26f.py <results dir> <Comparison.md>: markdown tables from the recomputed CSVs."""
import csv
import sys
from pathlib import Path

d, out = Path(sys.argv[1]), Path(sys.argv[2])


def rows(name):
    return list(csv.DictReader(open(d / name)))


L = {r['run']: r for r in rows('Levels.csv')}
V = {(r['case'], r['variant']): r for r in rows('Variant_minus_Reference.csv')}
I = {(r['case'], r['term']): r for r in rows('Interaction.csv')}
NAME = {'DFC_ZERO': '平穏・0%', 'DFC_M05': '平穏・−0.5%', 'DF_ZERO': '複合・0%', 'DF_M05': '複合・−0.5%'}
CASES = [(s, p) for s in NAME for p in ('SQ', 'F', 'N3')]


def x(tag, key):
    return float(L[tag][key])


def fm(v, n=1):
    return f'{0.0:,.{n}f}' if abs(v) < 0.5 * 10 ** -n else f'{v:+,.{n}f}'


def pl(v, n=1):
    return f'{v:,.{n}f}'


text = ['# M-26f 比較表', '',
        '単位は兆円(実質は固定価格または名目÷デフレーター)。累計は2027〜2055年度のフローの合計で、ストックは合計しない。',
        'R＝研究基準(省力化OFF)、C＝較正候補(省力化ON＋整合性修正2件)。平穏・複合は災害等の有無、0%・−0.5%は非労働成長率。', '']


def table(title, key, n=1):
    text.extend(['## ' + title, '', '| 条件 | 政策 | R | C | C−R |', '|---|---|---:|---:|---:|'])
    for s, p in CASES:
        a, b = x(f'R_{s}_{p}', key), x(f'C_{s}_{p}', key)
        text.append(f'| {NAME[s]} | {p} | {pl(a, n)} | {pl(b, n)} | {fm(b - a, n)} |')
    text.append('')


table('実質GDP 累計', 'real_gdp_sum')
table('実質GDP 2055年度', 'real_gdp_2055')
table('名目GDP 累計', 'nominal_gdp_sum')
table('名目GDP 2055年度', 'nominal_gdp_2055')
table('GDPデフレーター 2055年度', 'gdp_deflator_2055', 3)
table('実質家計可処分所得 累計', 'household_disposable_real_sum')
table('市場消費(固定価格) 累計', 'market_consumption_sum')
table('1人当たり実質賃金 2055年度(万円)', 'real_wage_per_worker_man_yen_2055')
table('企業の営業余剰(実質) 累計', 'corporate_operating_surplus_real_sum')
table('企業の納入投資(実質) 累計', 'investment_delivered_real_sum')
table('うち省力化の納入 累計', 'labour_saving_delivered_sum')
table('発注残 2055年度', 'backlog_carried_2055', 2)
table('生産的資本 2055年度', 'productive_capital_2055')
table('労働生産性 2055年度(実質GDP÷就業者、万円)', 'labour_productivity_man_yen_2055')
table('供給力 2055年度', 'capacity_2055')
table('稼働率 2055年度', 'utilisation_2055', 3)
table('企業の借入実行 累計', 'credit_executed_nfc_sum', 2)
table('政府債務 2055年度', 'government_debt_2055')

text.extend(['## 政策−SQ(実質GDP累計、実質可処分所得累計、政府債務2055年度)', '',
             '| 条件 | 政策 | GDP R | GDP C | 所得 R | 所得 C | 債務 R | 債務 C |', '|---|---|---:|---:|---:|---:|---:|---:|'])
for s, p in CASES:
    if p == 'SQ':
        continue
    vals = []
    for key in ('real_gdp_sum', 'household_disposable_real_sum', 'government_debt_2055'):
        for run in ('R', 'C'):
            vals.append(fm(x(f'{run}_{s}_{p}', key) - x(f'{run}_{s}_SQ', key)))
    text.append(f'| {NAME[s]} | {p} | ' + ' | '.join(vals) + ' |')
text.append('')

LABEL = dict(Ls='省力化のみ(修正なし)。基準R', Lb='修正A(簿価と効果)。基準Ls', Lw='修正B(目標の基準)。基準Ls',
             C='較正候補(省力化＋A＋B)。基準R', Zn='発注はするが労働効果OFF。基準R', Plo='φmax 0.03。基準C', Phi='φmax 0.20。基準C',
             Rlo='ρ0 0.25。基準C', Rhi='ρ0 0.40。基準C', Drob='δS 0.171(ロボット)。基準C', Dav='δS 0.271(4区分平均)。基準C',
             Dsw='δS 0.330(ソフトウェア)。基準C', Lag='稼働を1年遅らせる。基準C', Rw='賃金接続(研究)。基準R',
             Cw='賃金接続(研究)。基準C', RD='需要ショック。基準R', CD='需要ショック。基準C', RL='就業者−2%。基準R',
             CL='就業者−2%。基準C')
for c, title in (('DF_M05_SQ', '複合・−0.5%・SQ'), ('DF_ZERO_N3', '複合・0%・N3')):
    text.extend([f'## 代表ケースの単独効果と感度({title})', '',
                 '| 変更と基準 | 実質GDP累計 | 2055年度 | 名目GDP累計 | 営業余剰累計 | 実質賃金2055(万円) | 政府債務2055 | 省力化納入累計 |',
                 '|---|---:|---:|---:|---:|---:|---:|---:|'])
    for v, label in LABEL.items():
        r = V[c, v]
        text.append('| ' + label + ' | ' + ' | '.join(fm(float(r[k])) for k in (
            'real_gdp_sum', 'real_gdp_2055', 'nominal_gdp_sum', 'corporate_operating_surplus_real_sum',
            'real_wage_per_worker_man_yen_2055', 'government_debt_2055', 'labour_saving_delivered_sum')) + ' |')
    text.append('')
text.extend(['## 相互作用(同時の効果−単独効果の和)', '', '| 組合せ | ケース | 実質GDP累計 | 2055年度 | 政府債務2055 |',
             '|---|---|---:|---:|---:|'])
for term, label in (('wage_x_labour_saving', '賃金×省力化'), ('demand_x_labour_saving', '需要ショック×省力化'),
                    ('labour_shortage_x_labour_saving', '就業者減×省力化'), ('book_x_base_fix', '修正A×修正B')):
    for c in ('DF_M05_SQ', 'DF_ZERO_N3'):
        r = I[c, term]
        text.append(f"| {label} | {c} | {fm(float(r['real_gdp_sum']))} | {fm(float(r['real_gdp_2055']), 2)} | {fm(float(r['government_debt_2055']))} |")
text.extend(['', '年次の全系列は `results/Annual.csv`、全指標の水準は `results/Levels.csv`、差は `results/Candidate_minus_Base.csv` ほかを参照。',
             '需要ショックは2030年度以降の実質所得+5兆円の継続、就業者減は2030年度以降の−2%(いずれも診断用で、政策ではない)。', ''])
out.write_text('\n'.join(text), encoding='utf-8')
print('written', len(text))
