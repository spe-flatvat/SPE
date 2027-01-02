"""write_comparison_f.py <out dir with compare_f results> <target md>: Japanese comparison tables."""
import sys

import pandas as pd

src, target = sys.argv[1], sys.argv[2]
lv = pd.read_csv(f'{src}/Levels.csv')
pol = pd.read_csv(f'{src}/Policy_minus_SQ.csv')
CASES = [f'{c}_{g}_{p}' for c in ('DF', 'DFC') for g in ('M05', 'ZERO') for p in ('SQ', 'F', 'N3')]
CAND = 'SAIDX+NETCUR'
idx = lv.set_index(['variant', 'case'])
text = ['# M-26b補完 比較表\n',
        '対照(M-26aの固定原本)→ 限定接続候補(`SPE_M26B_LINK=SAIDX`+`SPE_M26BF_NETCUR=1`)。累計は2027–2055年度、単位は兆円です。',
        '「実質」はエンジンの固定価格数量、「実質換算」は名目値をGDPデフレーターで割った値です。年次値は `results/Annual.csv` にあります。\n']


def table(head, rows):
    out = ['| ' + ' | '.join(head) + ' |', '|---|' + '---:|' * (len(head) - 1)]
    out += ['| ' + ' | '.join(r) + ' |' for r in rows]
    return '\n'.join(out) + '\n'


def block(title, cols, digits=1):
    text.append(f'## {title}\n')
    rows = []
    for c in CASES:
        row = [c]
        for _, k in cols:
            a, b = idx.loc[('CONTROL', c), k], idx.loc[(CAND, c), k]
            row.append(f'{a:,.{digits}f} → {b:,.{digits}f}')
        rows.append(row)
    text.append(table(['ケース', *[n for n, _ in cols]], rows))


block('UNIDの総受払(政府以外を含むUNID全体)', [('受取累計', 'unid_received_sum'), ('支払累計', 'unid_paid_sum'),
                                  ('預金2055', 'unid_deposits_2055'), ('政府からの支払累計', 'to_unid_sum')])
text.append('正味(受取−支払)の累積が預金の増加です。相殺分は受取と支払の両方から同額が消えます。\n')
block('GDPと物価', [('実質GDP累計', 'real_gdp_sum'), ('希望需要累計', 'desired_volume_sum'),
                   ('名目GDP 2055', 'nominal_gdp_2055'), ('未充足の注文累計', 'unmet_orders_nominal_sum')])
block('物価水準と供給', [('物価2055(指数)', 'price_level_2055'), ('供給力2055', 'capacity_2055'),
                      ('需要制約の年数', 'demand_constrained_years'), ('純輸出・名目累計', 'net_exports_nominal_sum')], 2)
block('家計', [('市場消費・実質累計', 'market_consumption_sum'), ('可処分所得・実質換算累計', 'household_disposable_deflated_sum'),
              ('行動上の所得・実質換算累計', 'household_income_used_deflated_sum'), ('預金2055', 'household_deposits_2055')])
block('企業', [('投資・実質累計', 'firm_investment_real_sum'), ('拡張投資の希望累計', 'expansion_wanted_deflated_sum'),
              ('借入実行累計', 'credit_executed_nfc_sum'), ('預金2055', 'nfc_deposits_2055')])
block('政府', [('社会扶助現金累計', 'to_hh_social_assistance_sum'), ('基礎的収支累計', 'government_primary_balance_sum'),
              ('基礎的支出累計', 'government_primary_expenditure_sum'), ('債務2055', 'government_debt_2055')])

text.append('## 収入側・支出側の分離(DF_M05、対照との差)\n')
metrics = (('実質GDP累計', 'real_gdp_sum'), ('市場消費累計', 'market_consumption_sum'), ('政府債務2055', 'government_debt_2055'),
           ('UNID受取累計', 'unid_received_sum'), ('UNID支払累計', 'unid_paid_sum'), ('UNID預金2055', 'unid_deposits_2055'))
label = {'NETCUR': '収入側の相殺のみ', 'SAIDX': '支出側SAIDXのみ', CAND: '両側(候補)', 'M26B_PROXY': '参考:M-26b代理込み'}
for p in ('SQ', 'F', 'N3'):
    c = 'DF_M05_' + p
    rows = [[label[v]] + [f'{idx.loc[(v, c), k] - idx.loc[("CONTROL", c), k]:+,.1f}' for _, k in metrics] for v in label]
    text.append(f'### {c}\n')
    text.append(table(['条件', *[n for n, _ in metrics]], rows))
text.append('相殺は収入の支払と対の支出を同時に除くため、「相手のいない支出だけの相殺」は実行していません(非中立で、根拠がありません)。\n')

text.append('## 政策とSQの差(F・N3 − SQ)\n')
rows = []
names = {'CONTROL': '対照', 'NETCUR': '相殺のみ', 'SAIDX': 'SAIDXのみ', CAND: '候補', 'M26B_PROXY': '参考:代理込み'}
for env in ('DF_M05', 'DF_ZERO', 'DFC_M05', 'DFC_ZERO'):
    for p in ('F', 'N3'):
        for v, n in names.items():
            r = pol[(pol.environment == env) & (pol.policy == p) & (pol.variant == v)]
            if len(r):
                r = r.iloc[0]
                rows.append([f'{env} {p}', n, f'{r.real_gdp_sum:+,.1f}', f'{r.market_consumption_sum:+,.1f}',
                             f'{r.government_debt_2055:+,.1f}', f'{r.demand_constrained_years:+.0f}'])
text.append(table(['環境・政策', '条件', '実質GDP累計', '市場消費累計', '政府債務2055', '需要制約年数'], rows))
open(target, 'w').write('\n'.join(text))
