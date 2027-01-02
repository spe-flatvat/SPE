"""write_tables.py <aggregate dir> <Comparison.md> <Interaction_Sensitivity.md>: Japanese tables."""
import sys

import pandas as pd

src, cmp_md, int_md = sys.argv[1:4]
lv = pd.read_csv(f'{src}/Levels.csv').set_index(['variant', 'case'])
pol = pd.read_csv(f'{src}/Policy_minus_SQ.csv')
CASES = [f'{c}_{g}_{p}' for c in ('DF', 'DFC') for g in ('M05', 'ZERO') for p in ('SQ', 'F', 'N3')]
REP = ['DF_M05_SQ', 'DF_M05_F', 'DF_M05_N3', 'DF_ZERO_N3']


def table(head, rows):
    out = ['| ' + ' | '.join(head) + ' |', '|---|' + '---:|' * (len(head) - 1)]
    return '\n'.join(out + ['| ' + ' | '.join(r) + ' |' for r in rows]) + '\n'


def n(x, d=1):
    return f'{x:,.{d}f}'


def s(x, d=1):
    return f'{x:+,.{d}f}'


text = ['# M-26d 比較表\n',
        '各欄は「研究基準 → 統合候補」です。研究基準=SAIDX+弾性値整合+目標資本0.35(期待需要OFF)。統合候補=研究基準+発注残0.8+賃金0.15+省力化0.5。',
        '累計は2027–2055年度、兆円。「実質」は固定価格数量、「実質換算」は名目値をGDPデフレーターで割った値です。',
        'DF=複合リスク、DFC=平穏。M05=非労働成長−0.5%、ZERO=0%。OFF・SAIDX・M-26c候補を含む全数値は `results/Levels.csv`、年次値は `results/Annual.csv`。\n']


def block(title, cols):
    text.append(f'## {title}\n')
    rows = [[c] + [f'{n(lv.loc[("BASE", c), k], d)} → {n(lv.loc[("ALL", c), k], d)}' for _, k, d in cols] for c in CASES]
    text.append(table(['ケース', *[x[0] for x in cols]], rows))


block('GDP', [('実質GDP累計', 'real_gdp_sum', 0), ('名目GDP累計', 'nominal_gdp_sum', 0), ('実質GDP2055', 'real_gdp_2055', 1),
              ('物価2055', 'price_level_2055', 3)])
block('需要と供給', [('供給力2055', 'capacity_2055', 1), ('稼働率2055', 'utilisation_2055', 3),
                  ('未充足累計', 'unmet_volume_sum', 1), ('需要制約の年数', 'demand_constrained_years', 0)])
block('投資の流れ(実質累計)', [('希望', 'investment_wanted_real_sum', 0), ('発注', 'investment_placed_real_sum', 0),
                        ('納入=資本形成', 'investment_delivered_real_sum', 0), ('未納入', 'investment_undelivered_real_sum', 0),
                        ('発注残の繰越', 'backlog_carried_sum', 0), ('取消', 'cancelled_sum', 0)])
block('投資の内訳と資本', [('更新希望累計', 'replacement_wanted_real_sum', 0), ('拡張希望累計(省力化を含む)', 'expansion_wanted_real_sum', 0),
                   ('省力化納入累計', 'labour_saving_delivered_sum', 0), ('生産資本2055', 'productive_capital_2055', 0),
                   ('目標資本2055', 'target_capital_2055', 0)])
block('生産性と賃金', [('労働生産性2055', 'labour_productivity_2055', 3), ('労働(百万人)2055', 'labour_2055', 2),
                  ('1人当たり実質賃金2055', 'real_wage_per_worker_2055', 3), ('賃金総額(実質換算)累計', 'wage_bill_real_sum', 0)])
block('家計', [('可処分所得(実質換算)累計', 'household_disposable_real_sum', 0), ('市場消費累計', 'market_consumption_sum', 0),
             ('市場消費2055', 'market_consumption_2055', 1)])
block('企業と政府', [('非金融企業の営業余剰(実質換算)累計', 'nfc_operating_surplus_real_sum', 0), ('企業預金2055', 'nfc_deposits_2055', 0),
                ('借入申請累計', 'credit_request_nfc_sum', 1), ('企業借入残2055', 'nfc_loans_2055', 1),
                ('政府債務2055', 'government_debt_2055', 0)])

text.append('## 政策とSQの差(F・N3 − SQ)\n')
rows = []
names = dict(OFF='OFF対照', SAIDX='SAIDX', BASE='研究基準', ALL='統合候補')
for env in ('DF_M05', 'DF_ZERO', 'DFC_M05', 'DFC_ZERO'):
    for p in ('F', 'N3'):
        for v, label in names.items():
            r = pol[(pol.environment == env) & (pol.policy == p) & (pol.variant == v)].iloc[0]
            rows.append([f'{env} {p}', label, s(r.real_gdp_sum), s(r.market_consumption_sum),
                         s(r.household_disposable_real_sum), s(r.government_debt_2055), s(r.demand_constrained_years, 0)])
text.append(table(['環境・政策', '条件', '実質GDP累計', '市場消費累計', '可処分所得累計', '政府債務2055', '需要制約年数'], rows))
text.append('政策順位の評価には使えません。N3−SQは供給側の代理係数で大きく動き、符号が変わる環境があります。\n')
open(cmp_md, 'w').write('\n'.join(text))

metrics = (('実質GDP累計', 'real_gdp_sum', 1), ('市場消費累計', 'market_consumption_sum', 1), ('供給力2055', 'capacity_2055', 2),
           ('納入投資累計', 'investment_delivered_real_sum', 1), ('未充足累計', 'unmet_volume_sum', 1),
           ('営業余剰累計', 'nfc_operating_surplus_real_sum', 1), ('政府債務2055', 'government_debt_2055', 1),
           ('物価2055', 'price_level_2055', 3))
head = ['条件', *[x[0] for x in metrics]]


def effects(labels, cases):
    for c in cases:
        rows = [[label] + [s(lv.loc[(v, c), k] - lv.loc[('BASE', c), k], d) for _, k, d in metrics]
                for v, label in labels.items() if (v, c) in lv.index]
        text.append(f'### {c}\n')
        text.append(table(head, rows))


text = ['# M-26d 単独効果・相互作用・感度\n', '数値はすべて研究基準との差です(兆円、累計2027–2055年度)。\n', '## 単独・統合・物価\n']
effects(dict(BACKLOG='発注残のみ', WAGE='賃金のみ', SAVE='省力化のみ', SAVE_NOPROD='省力化の発注のみ(増強OFF)', ALL='統合',
             PRICE='物価係数0.26のみ', ALL_PRICE='統合+物価0.26', ALL_NOPAY='統合・支払能力の条件なし(診断)'), REP)

text.append('## 要因分解(統合=単独の和+2つの組+3つ同時)\n')
inter = pd.read_csv(f'{src}/Switch_Interaction.csv').set_index(['case', 'metric'])
cols = ['integrated', 'backlog', 'wage', 'save', 'backlog_x_wage', 'backlog_x_save', 'wage_x_save', 'three_way']
for c in REP:
    rows = [[label] + [s(inter.loc[(c, k), x], d) for x in cols] for label, k, d in metrics]
    text.append(f'### {c}\n')
    text.append(table(['指標', '統合', '発注残', '賃金', '省力化', '発注残×賃金', '発注残×省力化', '賃金×省力化', '3つ同時'], rows))

text.append('## 係数感度\n')
effects(dict(BACKLOG_05='繰越0.5', BACKLOG='繰越0.8', BACKLOG_10='繰越1.0', WAGE_009='λ=0.092', WAGE='λ=0.15', WAGE_033='λ=0.33',
             SAVE_025='θ=0.25', SAVE='θ=0.5(省力化の基本)', SAVE_10='θ=1.0', RHO_025='ρ0=0.25', RHO_040='ρ0=0.40',
             PHIMAX_005='φmax=0.05', PHIMAX_020='φmax=0.20', DELTA_010='δS=0.10', DELTA_0315='δS=0.315',
             ALL_K0='統合・目標資本0', ALL='統合・目標資本0.35', ALL_K10='統合・目標資本1.0'), ['DF_M05_SQ', 'DF_M05_N3'])

eff = pd.read_csv(f'{src}/Shock_Effects_Summary.csv')
text.append('## ショック診断\n')
text.append('2030年度から入れた診断で、政策効果ではありません。D=家計給付 年+5兆、T=技術+1%、L=労働+1%、Lm=労働−2%、I=拡張発注+5兆(2030年のみ)、DL=DとL。各構成の無ショックとの差(累計2030–2055年度)。2029年度までの差はすべて0です。\n')
names = dict(BASE='基準', ALL='統合')
rows = [[f'{r.case} {r.shock}', names[r.config], s(r.real_gdp_cum2030), s(r.market_consumption_cum2030), s(r.desired_volume_cum2030),
         s(r.capacity_2055, 2), s(r.labour_saving_delivered_cum2030, 2), s(r.price_level_2055, 3),
         s(r.nfc_operating_surplus_real_cum2030), s(r.government_debt_2055)] for r in eff.itertuples()]
text.append(table(['ケース・ショック', '構成', '実質GDP', '市場消費', '希望需要', '供給力2055', '省力化納入', '物価2055', '営業余剰', '政府債務2055'], rows))
it = pd.read_csv(f'{src}/Shock_Interaction_Summary.csv')
rows = [[r.case, names[r.config], s(r.real_gdp_cum2030, 2), s(r.market_consumption_cum2030, 2), s(r.capacity_2055, 3)]
        for r in it.itertuples()]
text.append('### 需要×労働の相互作用 Y(DL) − Y(D) − Y(L) + Y(0)\n')
text.append(table(['ケース', '構成', '累計実質GDP', '累計市場消費', '供給力2055'], rows))
open(int_md, 'w').write('\n'.join(text))
