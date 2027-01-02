#!/usr/bin/env python3
"""tables_m26e.py <agg dir> <Comparison.md>: Japanese comparison tables from Levels.csv and Flow_Checks.csv."""
import csv
import sys
from pathlib import Path

agg, out = Path(sys.argv[1]), Path(sys.argv[2])
L = {r['run']: r for r in csv.DictReader(open(agg / 'Levels.csv'))}
C = {r['run']: r for r in csv.DictReader(open(agg / 'Flow_Checks.csv'))}
CASES = ['%s_%s_%s' % (a, b, c) for a in ('DF', 'DFC') for b in ('M05', 'ZERO') for c in ('SQ', 'F', 'N3')]
REP = ['DF_M05_SQ', 'DF_M05_F', 'DF_M05_N3', 'DF_ZERO_N3']


def v(run, col):
    return float(L[run].get(col) or 0)


def md(head, rows):
    return '\n'.join(['| ' + ' | '.join(head) + ' |', '|---|' + '---:|' * (len(head) - 1)]
                     + ['| ' + ' | '.join(r) + ' |' for r in rows]) + '\n'


def z(x, d=2):
    return f'{0.0 if abs(x) < 0.5 * 10 ** -d else x:,.{d}f}'


def dz(x, d=2):
    return f'{0.0 if abs(x) < 0.5 * 10 ** -d else x:+,.{d}f}'


def pair(a, b, col, d=2):
    return f'{z(v(a, col), d)} → {z(v(b, col), d)}'


t = ['# M-26e 比較表\n',
     'R=研究基準(SAIDX+弾性値整合+目標資本0.35+発注残0.8)、N=R+資金接続(FINLIQ)+期中不足の審査接続(INYEAR)+部門帰属(ATTRIB)。',
     '累計は2027–2055年度、兆円。「実質」は固定価格数量または名目÷GDPデフレーター。全列は `results/Levels.csv`、年次値は `results/Annual.csv`。\n']
t += ['## 1. 12ケース: 資金不足と未納入(R → N)\n', md(
    ['ケース', '金融の借入(累計)', '金融の設備未納入', '金融の未払(新規)', '政府の未払(新規)', '厳密GDP検査'],
    [[c, z(v('N_' + c, 'fin_draw_sum')), pair('R_' + c, 'N_' + c, 'capex_undelivered_FIN_sum'),
      pair('R_' + c, 'N_' + c, 'unpaid_new_FIN_sum'), pair('R_' + c, 'N_' + c, 'unpaid_new_GOV_sum'),
      f"{C['R_' + c]['strict_expenditure_check']} → {C['N_' + c]['strict_expenditure_check']}"] for c in CASES])]
MAIN = [('real_gdp_sum', '実質GDP累計'), ('capacity_2055', '供給能力2055'), ('productive_capital_2055', '生産資本2055'),
        ('household_disposable_real_sum', '実質家計可処分所得累計'), ('household_consumption_demand_real_sum', '実質家計消費需要累計'),
        ('price_level_2055', '物価水準2055'), ('nfc_operating_surplus_real_sum', '企業の実質営業余剰累計'),
        ('government_debt_2055', '政府債務2055'), ('bank_capital_ratio_2055', '銀行自己資本比率2055'),
        ('bank_liquidity_ratio_2055', '銀行流動性比率2055')]
t += ['## 2. 12ケース: 主要指標の差(N − R)\n', md(
    ['ケース'] + [n for _, n in MAIN],
    [[c] + [dz(v('N_' + c, k) - v('R_' + c, k), 3) for k, _ in MAIN] for c in CASES])]
t += ['## 3. 代表4ケース: 単独効果と統合(賃金・省力化ON)との相互作用\n',
      'Fl=FINLIQのみ、Iy=INYEARのみ、At=ATTRIBのみ、C=M-26d統合候補、CN=C+3スイッチ。\n']
rows = []
for c in REP:
    for col, name in MAIN[:4] + [('investment_delivered_real_sum', '納入投資累計'), ('government_debt_2055', '政府債務2055')]:
        base = v('R_' + c, col)
        rows.append([f'{c} {name}', z(base)] + [dz(v(p + '_' + c, col) - base, 3) for p in ('Fl', 'Iy', 'At', 'N')]
                    + [dz(v('CN_' + c, col) - v('C_' + c, col), 3)])
t += [md(['ケース・指標', 'R', 'Fl−R', 'Iy−R', 'At−R', 'N−R', 'CN−C'], rows)]
SH = [('SIr', '期中不足・接続なし'), ('SIn', '期中不足・接続あり'), ('SIh', '同・承認50%'), ('SIz', '同・承認0'),
      ('SEr', '期首から不足・接続なし'), ('SEn', '期首から不足・接続あり'), ('Kp', '金融の借入上限を預金の0.02%'), ('Kz', '金融の借入上限0')]
for c in ('DF_M05_SQ', 'DF_M05_N3'):
    t += [f'## 4. 資金不足ショックと信用条件: {c}\n', '企業ショックは2030年度以降、企業の投資に充てる自己資金を0.4倍(未使用分は預金に残る)。\n', md(
        ['条件', '企業の申請', '承認', '利用可能', '実行', '返済', '納入投資', '実質GDP累計', '金融の借入', '厳密GDP'],
        [['R(ショックなし)', '0.00', '0.00', '0.00', '0.00', '0.00', z(v('R_' + c, 'investment_delivered_real_sum')),
          z(v('R_' + c, 'real_gdp_sum')), '0.00', C['R_' + c]['strict_expenditure_check']]] +
        [[n, z(v(p + '_' + c, 'credit_request_nfc_sum')), z(v(p + '_' + c, 'credit_approved_nfc_sum')),
          z(v(p + '_' + c, 'credit_usable_nfc_sum')), z(v(p + '_' + c, 'credit_executed_nfc_sum')),
          z(v(p + '_' + c, 'credit_repaid_nfc_sum')), z(v(p + '_' + c, 'investment_delivered_real_sum')),
          z(v(p + '_' + c, 'real_gdp_sum')), z(v(p + '_' + c, 'fin_draw_sum')),
          C[p + '_' + c]['strict_expenditure_check']] for p, n in SH])]
t += ['## 5. 政策間の差(実質GDP累計、対SQ)\n', md(['環境', 'R F−SQ', 'N F−SQ', 'R N3−SQ', 'N N3−SQ'], [
    [a] + [dz(v(f'{p}_{a}_{q}', 'real_gdp_sum') - v(f'{p}_{a}_SQ', 'real_gdp_sum')) for q in ('F', 'N3') for p in ('R', 'N')]
    for a in ('DF_M05', 'DF_ZERO', 'DFC_M05', 'DFC_ZERO')])]
out.write_text('\n'.join(t), encoding='utf-8')
