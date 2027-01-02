"""write_comparison.py <cmp dir> <out md> : Japanese comparison tables from compare.py output."""
import sys

import pandas as pd

cmp_dir, target = sys.argv[1], sys.argv[2]
levels = pd.read_csv(f'{cmp_dir}/Levels.csv')
diff = pd.read_csv(f'{cmp_dir}/Link_minus_Control.csv')
policy = pd.read_csv(f'{cmp_dir}/Policy_minus_SQ.csv')
MAIN = 'SAIDX+CAPXFER+LAND'
CASES = ['%s_%s_%s' % (a, b, c) for a in ('DF', 'DFC') for b in ('M05', 'ZERO') for c in ('SQ', 'F', 'N3')]
control = levels[levels.variant == 'CONTROL'].set_index('case')
linked = levels[levels.variant == MAIN].set_index('case')


def table(head, rows):
    out = ['| ' + ' | '.join(head) + ' |', '|---|' + '---:|' * (len(head) - 1)]
    out += ['| ' + ' | '.join(r) + ' |' for r in rows]
    return '\n'.join(out) + '\n'


def pair(metrics):
    rows = []
    for c in CASES:
        row = [c]
        for name in metrics:
            a, b = control.loc[c, name], linked.loc[c, name]
            row.append(f'{a:,.1f} → {b:,.1f}')
        rows.append(row)
    return rows


text = ['# M-26b 比較表\n',
        '対照は固定済みの M-26a 基準(最終DF+配当区間解法ON)、接続後は `SPE_M26B_LINK=SAIDX,CAPXFER,LAND`。',
        '各欄は「対照 → 接続後」。累計は2027–2055年度。単位は兆円。「実質」はエンジンの固定価格数量、',
        '「実質換算」は名目値をGDPデフレーターで割った値です。年次値は `results/Annual.csv`。\n']
for title, cols, names in (
        ('GDPと需要', ['希望需要(累計)', '実質GDP(累計)', '名目GDP(2055)', '未充足の注文額(累計・名目)'],
         ['desired_volume_sum', 'real_gdp_sum', 'nominal_gdp_2055', 'unmet_orders_nominal_sum']),
        ('家計', ['可処分所得・実質換算(累計)', '消費判断に使う所得・実質換算(累計)', '市場消費・実質(累計)', '預金(2055)'],
         ['household_disposable_deflated_sum', 'household_income_used_deflated_sum', 'market_consumption_sum',
          'household_deposits_2055']),
        ('企業', ['営業余剰・実質換算(累計)', '預金(2055)', '更新投資の実行可能額・実質換算(累計)', '拡張投資の希望(累計)'],
         ['operating_surplus_deflated_sum', 'nfc_deposits_2055', 'replacement_financed_deflated_sum',
          'expansion_wanted_deflated_sum']),
        ('投資・資本・供給力', ['企業投資・実質(累計)', '生産資本(2055)', '供給力(2055)', '需要制約の年数'],
         ['firm_investment_real_sum', 'productive_capital_2055', 'capacity_2055', 'demand_constrained_years']),
        ('借入', ['NFC申請(累計)', 'NFC承認(累計)', 'NFC実行(累計)', '家計実行(累計)'],
         ['credit_request_nfc_sum', 'credit_approved_nfc_sum', 'credit_executed_nfc_sum', 'credit_executed_hh_sum']),
        ('政府', ['基礎的収支(累計)', '基礎的支出(累計)', '債務(2055)', '未払(2055)'],
         ['government_primary_balance_sum', 'government_primary_expenditure_sum', 'government_debt_2055',
          'government_unpaid_2055']),
        ('対外とUNID', ['純輸出・名目(累計)', '海外の預金(2055)', 'UNIDへの支払(累計)', 'UNID預金(2055)'],
         ['net_exports_nominal_sum', 'rest_of_world_deposits_2055', 'to_unid_sum', 'unid_deposits_2055'])):
    text.append(f'## {title}\n')
    text.append(table(['ケース', *cols], pair(names)))

text.append('## 受取先別の単独効果と感度(DF_M05、対照との差)\n')
metrics = (('実質GDP累計', 'real_gdp_sum'), ('市場消費累計', 'market_consumption_sum'),
           ('名目GDP 2055', 'nominal_gdp_2055'), ('家計預金 2055', 'household_deposits_2055'),
           ('企業預金 2055', 'nfc_deposits_2055'), ('政府債務 2055', 'government_debt_2055'),
           ('UNID預金 2055', 'unid_deposits_2055'))
for p in ('SQ', 'F', 'N3'):
    case = 'DF_M05_' + p
    rows = []
    for v in ('SAIDX', 'CAPXFER', 'LAND', MAIN, 'LINK+EMPREL', 'LINK(capital to NFC)'):
        r = diff[(diff.case == case) & (diff.variant == v)].iloc[0]
        rows.append([v] + [f'{r[k]:+,.1f}' for _, k in metrics])
    text.append(f'### {case}\n')
    text.append(table(['接続', *[n for n, _ in metrics]], rows))

text.append('## 政策とSQの差(F・N3 − SQ)\n')
rows = []
for _, r in policy.iterrows():
    rows.append([f'{r.environment} {r.policy}', '接続後' if r.variant == MAIN else '対照',
                 f'{r.real_gdp_sum:+,.1f}', f'{r.real_gdp_2055:+,.1f}', f'{r.market_consumption_sum:+,.1f}',
                 f'{r.government_debt_2055:+,.1f}', f'{r.demand_constrained_years:+.0f}'])
text.append(table(['環境・政策', '条件', '実質GDP累計', '実質GDP 2055', '市場消費累計', '政府債務 2055', '需要制約年数'], rows))
open(target, 'w').write('\n'.join(text))
