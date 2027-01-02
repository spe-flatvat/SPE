"""write_tables.py <out dir> <Comparison.md> <Interaction_Sensitivity.md>: Japanese tables from compare/interaction."""
import sys

import pandas as pd

src, cmp_md, int_md = sys.argv[1:4]
lv = pd.read_csv(f'{src}/Levels.csv').set_index(['variant', 'case'])
pol = pd.read_csv(f'{src}/Policy_minus_SQ.csv')
CASES = [f'{c}_{g}_{p}' for c in ('DF', 'DFC') for g in ('M05', 'ZERO') for p in ('SQ', 'F', 'N3')]


def table(head, rows):
    out = ['| ' + ' | '.join(head) + ' |', '|---|' + '---:|' * (len(head) - 1)]
    return '\n'.join(out + ['| ' + ' | '.join(r) + ' |' for r in rows]) + '\n'


def n(x, d=1):
    return f'{x:,.{d}f}'


def s(x, d=1):
    return f'{x:+,.{d}f}'


text = ['# M-26c 比較表\n',
        'SAIDX基準(M-26bの固定原本)→ 統合研究候補(SAIDX+期待需要+目標資本0.35+弾性値整合)。',
        '累計は2027–2055年度、兆円。「実質」は固定価格数量、「実質換算」は名目値をGDPデフレーターで割った値です。',
        'DF=複合リスク、DFC=平穏。M05=非労働成長−0.5%、ZERO=0%。年次値は `results/Annual.csv`、OFF対照を含む全数値は `results/Levels.csv`。\n']


def block(title, cols):
    text.append(f'## {title}\n')
    rows = []
    for c in CASES:
        rows.append([c] + [f'{n(lv.loc[("SAIDX", c), k], d)} → {n(lv.loc[("CAND", c), k], d)}' for _, k, d in cols])
    text.append(table(['ケース', *[x[0] for x in cols]], rows))


block('GDPと消費', [('実質GDP累計', 'real_gdp_sum', 1), ('市場消費累計', 'market_consumption_sum', 1),
                   ('可処分所得・実質換算累計', 'household_disposable_deflated_sum', 1), ('物価2055', 'price_level_2055', 3)])
block('需要と供給', [('期待需要累計', 'expected_demand_sum', 0), ('希望需要累計', 'desired_volume_sum', 0),
                  ('未充足累計', 'unmet_volume_sum', 1), ('供給力2055', 'capacity_2055', 1), ('需要制約の年数', 'demand_constraineds', 0)])
block('資本と投資', [('目標資本2055', 'target_capital_2055', 0), ('生産資本2055', 'productive_capital_2055', 0),
                  ('更新発注・実質換算累計', 'replacement_wanted_deflated_sum', 0),
                  ('拡張発注・実質換算累計', 'expansion_wanted_deflated_sum', 2), ('企業投資・実質累計', 'firm_investment_real_sum', 0)])
block('融資・労働・財政', [('融資申請累計', 'credit_request_nfc_sum', 1), ('融資承認累計', 'credit_approved_nfc_sum', 1),
                       ('融資実行累計', 'credit_executed_nfc_sum', 1), ('労働(百万人)2055', 'labour_2055', 2),
                       ('技術指数2055', 'technology_2055', 3), ('政府債務2055', 'government_debt_2055', 1)])

text.append('## 政策とSQの差(F・N3 − SQ)\n')
rows = []
names = dict(OFF='OFF対照', SAIDX='SAIDX基準', CAND='統合候補')
for env in ('DF_M05', 'DF_ZERO', 'DFC_M05', 'DFC_ZERO'):
    for p in ('F', 'N3'):
        for v, label in names.items():
            r = pol[(pol.environment == env) & (pol.policy == p) & (pol.variant == v)].iloc[0]
            rows.append([f'{env} {p}', label, s(r.real_gdp_sum), s(r.market_consumption_sum),
                         s(r.household_disposable_deflated_sum), s(r.government_debt_2055), s(r.demand_constraineds, 0)])
text.append(table(['環境・政策', '条件', '実質GDP累計', '市場消費累計', '可処分所得累計', '政府債務2055', '需要制約年数'], rows))

text.append('## 各スイッチの単独効果(SAIDX基準との差)\n')
metrics = (('実質GDP累計', 'real_gdp_sum', 1), ('市場消費累計', 'market_consumption_sum', 1), ('生産資本2055', 'productive_capital_2055', 1),
           ('供給力2055', 'capacity_2055', 2), ('未充足累計', 'unmet_volume_sum', 1), ('需要制約年数', 'demand_constraineds', 0),
           ('拡張の年数', 'expansion_years', 0))
labels = dict(EXPECT='期待需要のみ', TARGET='目標資本0.35のみ', ALPHA='弾性値整合のみ', CAND='統合(3つ)', K0='期待+弾性値(係数0)', K1='統合・係数1.0')
for c in ('DF_M05_SQ', 'DF_M05_F', 'DF_M05_N3', 'DF_ZERO_N3'):
    rows = [[label] + [s(lv.loc[(v, c), k] - lv.loc[('SAIDX', c), k], d) for _, k, d in metrics]
            for v, label in labels.items() if (v, c) in lv.index]
    text.append(f'### {c}\n')
    text.append(table(['条件', *[x[0] for x in metrics]], rows))
open(cmp_md, 'w').write('\n'.join(text))

eff, inter = pd.read_csv(f'{src}/Shock_Effects_Summary.csv'), pd.read_csv(f'{src}/Interaction_Summary.csv')
text = ['# M-26c 相互作用・感度の結果\n',
        '2030年度から入れた診断ショックです(政策効果ではありません)。D=家計給付 年+5兆(継続)、T=技術水準+1%(継続)、L=労働投入+1%(継続)、I=企業の能力拡張発注+5兆(2030年のみ)。D2=+10兆、T2=+2%。',
        'ケースは供給制約の DF_M05_SQ と、需要制約の DF_ZERO_N3。数値は各構成の無ショックとの差で、累計は2030–2055年度(兆円)。2029年度までの差は全実行で0です。\n',
        '## 単独・複合ショック\n']
names = dict(SAIDX='基準', CAND='候補')
rows = []
for r in eff.itertuples():
    rows.append([f'{r.case} {r.shock}', names[r.config], s(r.real_gdp_cum2030), s(r.market_consumption_cum2030),
                 s(r.desired_volume_cum2030), s(r.capacity_2055, 2), s(r.price_level_2055, 3), n(r.real_gdp_end_over_peak, 2)])
text.append(table(['ケース・ショック', '構成', '実質GDP累計', '市場消費累計', '希望需要累計', '供給力2055', '物価2055', 'GDP差の2055/最大'], rows))
text.append('## 相互作用 Y(AB) − Y(A) − Y(B) + Y(0)\n')
rows = []
for r in inter.itertuples():
    rows.append([f'{r.case} {r.pair}', names[r.config], s(r.real_gdp_cum2030, 2), s(r.market_consumption_cum2030, 2),
                 s(r.capacity_2055, 3), s(r.real_gdp_2030, 2), s(r.real_gdp_2035, 2), s(r.real_gdp_2045, 2), s(r.real_gdp_2055y, 2)])
text.append(table(['ケース・組', '構成', '累計実質GDP', '累計市場消費', '供給力2055', '2030', '2035', '2045', '2055'], rows))
open(int_md, 'w').write('\n'.join(text))
