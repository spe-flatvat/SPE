#!/usr/bin/env python3
"""Write Comparison.md from the analysis outputs.  usage: tables.py OUT_DIR COMPARISON_MD"""
import sys
from pathlib import Path
import pandas as pd

out, md = Path(sys.argv[1]), Path(sys.argv[2])
S = pd.read_csv(out / 'Summary.csv').set_index(['variant', 'case'])
A = pd.read_csv(out / 'Annual.csv')
V = pd.read_csv(out / 'Versus_SQ.csv')
C = pd.read_csv(out / 'Crisis_Loss.csv')
S['market_consumption_cum'] = S.consumption_real_cum - S.owner_service_real_cum
CASES = ['ZERO_SQ', 'ZERO_F', 'ZERO_N3', 'M05_SQ', 'M05_F', 'M05_N3']
LABEL = dict(ZERO_SQ='0% SQ', ZERO_F='0% F', ZERO_N3='0% N3', M05_SQ='-0.5% SQ', M05_F='-0.5% F', M05_N3='-0.5% N3')
L = []


def num(x, signed=False):
    if pd.isna(x):
        return '-'
    x = 0.0 if abs(x) < 0.05 else x
    return ('%+.1f' if signed and x else '%.1f') % x


def table(head, rows):
    L.append('| ' + ' | '.join(head) + ' |')
    L.append('|' + '---|' + '---:|' * (len(head) - 1))
    for r in rows:
        L.append('| ' + ' | '.join(r) + ' |')
    L.append('')


ITEMS = [('実質GDP 累計', 'real_gdp_cum'), ('　うち帰属家賃', 'owner_service_real_cum'),
         ('　帰属家賃を除くGDP', 'market_output_ex_dwelling_service_cum'), ('消費 累計', 'consumption_real_cum'),
         ('　うち市場消費', 'market_consumption_cum'), ('家計可処分所得 累計', 'household_income_real_cum'),
         ('家計貯蓄 累計', 'saving_real_cum'), ('企業投資 累計', 'firm_investment_real_cum'),
         ('住宅投資（家計の支出）累計', 'housing_investment_real_cum'), ('政府投資 累計', 'government_investment_real_cum'),
         ('持ち家（H）純増 累計', 'dwelling_net_investment_cum'), ('実質GDP 2055', 'real_gdp_2055'),
         ('政府債務 2055（名目）', 'government_debt_2055'), ('住宅ストックH 2055', 'asset_H_close_2055'),
         ('総資本 2055', 'capital_close_2055'), ('家計借入残高 2055', 'loans_hh_close_2055'),
         ('家計預金 2055', 'hh_deposit_close_2055'), ('家計の新規借入 累計', 'executed_hh_cum'),
         ('家計の元本返済 累計', 'hh_principal_total_cum'), ('家計の支払利息 累計', 'interest_paid_hh_cum'),
         ('企業借入残高 2055', 'loans_nfc_close_2055')]


def block(title, a, b, cases=CASES, items=ITEMS, level=False):
    L.append('### ' + title)
    L.append('')
    rows = []
    for name, col in items:
        s = S.loc[a].reindex(cases)[col] - (0 if level else S.loc[b].reindex(cases)[col])
        rows.append([name] + [num(x, not level) for x in s])
    table(['項目'] + [LABEL[c] for c in cases], rows)


L += ['# M-25f補完 Comparison', '',
      '単位は兆円。実質値は特記がなければモデルの実質値。累計は2027〜2055年度。自己集計で、独立検算ではない。', '',
      '- **CAL**：固定対照（0e8087c2の原本を再利用）。', '- **HS**：修正版（持ち家への範囲修正＋持ち家の償却率＋復旧の家計帰属）。', '',
      '## 1. 水準（HS）', '']
block('HS 複合ショック', 'HS', None, level=True)
block('HS 平穏', 'HSC', None, level=True)
L += ['## 2. 修正版 − CAL', '']
block('複合ショック：HS − CAL', 'HS', 'CAL')
block('平穏：HS − CAL', 'HSC', 'CALC')
L += ['## 3. 寄与の分離', '', '順に足すと HS − CAL になる。順番を変えると値は少し変わり得る。', '']
short = [x for x in ITEMS if x[1] in ('real_gdp_cum', 'owner_service_real_cum', 'market_output_ex_dwelling_service_cum',
                                      'market_consumption_cum', 'firm_investment_real_cum', 'housing_investment_real_cum',
                                      'government_debt_2055', 'asset_H_close_2055', 'capital_close_2055', 'hh_deposit_close_2055')]
block('① 範囲修正のみ（RO − CAL、住宅償却率は5.9%のまま）複合', 'RO', 'CAL', items=short)
block('② 償却率 5.9%→6.117%（HSN − RO）複合', 'HSN', 'RO', items=short)
block('③ 復旧の家計帰属（HS − HSN）複合', 'HS', 'HSN', items=short)
block('① 範囲修正のみ（ROC − CALC）平穏', 'ROC', 'CALC', items=short)
block('② 償却率（HSC − ROC）平穏。復旧がないので③はない', 'HSC', 'ROC', items=short)
L += ['## 4. 感度（−0.5%・複合、HSとの差）', '', 'T75・T90は持ち家の価値比率θを0.75・0.90にした場合。ALLは政府資本の被害も含めた比率で民間半分を分ける場合。', '']
for v, t in (('T75', 'θ=0.75 − HS'), ('T90', 'θ=0.90 − HS'), ('ALL', 'ALL − HS')):
    block(t, v, 'HS', cases=['M05_SQ', 'M05_F', 'M05_N3'], items=short)
L += ['## 5. 政策差（対SQ）', '']
order = ['CAL', 'RO', 'HSN', 'HS', 'T75', 'T90', 'ALL', 'CALC', 'ROC', 'HSC']
for col, name in (('real_gdp_cum_vs_SQ', '実質GDP累計'), ('consumption_real_cum_vs_SQ', '消費累計'),
                  ('government_debt_2055_vs_SQ', '政府債務2055')):
    L += ['### ' + name, '']
    t = V.pivot_table(index=['growth', 'policy'], columns='variant', values=col)
    cols = [x for x in order if x in t]
    table(['条件'] + cols, [[('0% ' if g == 'ZERO' else '-0.5% ') + p] + [num(t.loc[(g, p), x], True) for x in cols]
                          for g, p in [('ZERO', 'F'), ('ZERO', 'N3'), ('M05', 'F'), ('M05', 'N3')]])
L += ['CALC・ROC・HSCは平穏、その他は複合ショック。', '', '## 6. 複合ショックの損失（平穏 − 複合）', '']
for v, t in (('M25f_CAL', 'CAL'), ('HS_candidate', 'HS')):
    d = C[C.variant == v].set_index('case')
    L += ['### ' + t, '']
    table(['項目'] + [LABEL[c] for c in CASES], [[n] + [num(d.loc[c, k]) for c in CASES] for n, k in (
        ('実質GDP損失 累計', 'real_gdp_loss_cum'), ('消費損失 累計', 'consumption_real_loss_cum'),
        ('企業投資の損失 累計', 'firm_investment_real_loss_cum'), ('住宅投資の損失 累計', 'housing_investment_real_loss_cum'),
        ('被害額 累計', 'disaster_damage_cum'), ('政府債務2055の増加', 'government_debt_2055_increase'))])
L += ['## 7. 復旧の分担（累計、複合）', '',
      '支出は復旧発注の引渡し額（実質）。被害と復旧は資産区分ごとの実質額。支出と復旧の比は制度設定（支出1.2、復旧0.85）による。', '']
rec = []
for v in ('CAL', 'HS'):
    for c in ('ZERO_SQ', 'M05_SQ', 'M05_N3'):
        d = A[(A.variant == v) & (A.case == c)]
        g = lambda k: num(d[k].fillna(0).sum()) if k in d else '-'
        hh = d.recon_hh_delivered.fillna(0).sum() if 'recon_hh_delivered' in d else 0.0
        private = d.recon_private_delivered.fillna(0).sum() if 'recon_private_delivered' in d else float('nan')
        public = d.recon_public_delivered.fillna(0).sum() if 'recon_public_delivered' in d else float('nan')
        rec.append([v + ' ' + LABEL[c], num(public), num(private - hh), num(hh), g('asset_H_damage'), g('asset_H_repair'),
                    g('asset_B_damage'), g('asset_G_damage')])
table(['条件', '公費支出', '企業支出', '家計支出', 'H被害', 'H復旧', 'B被害', 'G被害'], rec)
L += ['## 8. 資産区分ごとの累計（−0.5% SQ 複合）', '']
rows = []
for a, name in (('B', 'B 事業資産（賃貸住宅を含む）'), ('N', 'N 非営利'), ('H', 'H 住宅'), ('G', 'G 一般政府')):
    for v in ('CAL', 'HS'):
        d = A[(A.variant == v) & (A.case == 'M05_SQ')].set_index('year')
        rows.append([name + ' ' + v, num(d['asset_%s_open' % a].loc[2027])] + [num(d['asset_%s_%s' % (a, i)].sum()) for i in ('invest', 'dep', 'damage', 'repair')]
                    + [num(d['asset_%s_close' % a].loc[2055])])
table(['区分', '期首2027', '投資', '減耗', '被害', '復旧', '期末2055'], rows)
L += ['## 9. 年次（−0.5% SQ 複合）', '', '全ケース・全年度・全項目は results/Annual.csv。', '']
years = [2027, 2028, 2030, 2035, 2040, 2045, 2050, 2055]
for name, col in (('実質GDP', 'real_gdp'), ('帰属家賃', 'owner_service_real'), ('帰属家賃を除くGDP', 'market_output_ex_dwelling_service'),
                  ('消費', 'consumption_real'), ('家計可処分所得', 'household_income_real'), ('住宅ストックH（期末）', 'asset_H_close'),
                  ('H純増', 'dwelling_net_investment'), ('住宅投資（家計の支出）', 'housing_investment_real'), ('企業投資', 'firm_investment_real'),
                  ('家計の復旧支出', 'recon_hh_delivered'), ('家計借入残高', 'loans_hh_close'), ('家計の元本返済', 'hh_principal_total'),
                  ('企業借入残高', 'loans_nfc_close'), ('政府債務', 'government_debt')):
    L += ['### ' + name, '']
    rows = []
    for v in ('CAL', 'HS'):
        d = A[(A.variant == v) & (A.case == 'M05_SQ')].set_index('year')
        rows.append([v] + [num(d[col].get(y, float('nan'))) if col in d else '-' for y in years])
    table(['版'] + [str(y) for y in years], rows)
md.write_text('\n'.join(L), encoding='utf-8')
print(len(L), 'lines')
