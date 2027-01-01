#!/usr/bin/env python3
"""Write Comparison.md from the analysis outputs.  usage: tables.py OUT_DIR COMPARISON_MD"""
import sys
from pathlib import Path
import pandas as pd

out, md = Path(sys.argv[1]), Path(sys.argv[2])
S = pd.read_csv(out / 'Summary.csv').set_index(['variant', 'case'])
A = pd.read_csv(out / 'Annual.csv')
V = pd.read_csv(out / 'Versus_SQ.csv')
CASES = ['ZERO_SQ', 'ZERO_F', 'ZERO_N3', 'M05_SQ', 'M05_F', 'M05_N3']
LABEL = dict(ZERO_SQ='0% SQ', ZERO_F='0% F', ZERO_N3='0% N3', M05_SQ='-0.5% SQ', M05_F='-0.5% F', M05_N3='-0.5% N3')
M05 = ['M05_SQ', 'M05_F', 'M05_N3']
L = []


def num(x, signed=False, digits=1):
    if pd.isna(x):
        return '-'
    x = 0.0 if abs(x) < 0.5 * 10 ** -digits else x
    return ('%+.*f' if signed and x else '%.*f') % (digits, x)


def table(head, rows):
    L.append('| ' + ' | '.join(head) + ' |')
    L.append('|' + '---|' + '---:|' * (len(head) - 1))
    for r in rows:
        L.append('| ' + ' | '.join(r) + ' |')
    L.append('')


CUM = [('市場消費', 'market_consumption_money_real_cum'), ('帰属家賃', 'owner_service_real_cum'),
       ('総消費', 'total_consumption_real_cum'), ('現金所得（家計ルールの入力）', 'cash_income_real_cum'),
       ('可処分所得（モデル勘定）', 'household_income_real_cum'), ('総可処分所得（非現金の増分込み）', 'disposable_total_real_cum'),
       ('貯蓄（総所得−総消費）', 'saving_total_real_cum'), ('住宅投資（家計の支出）', 'housing_investment_real_cum'),
       ('企業投資', 'firm_investment_real_cum'), ('政府投資', 'government_investment_real_cum'), ('実質GDP', 'real_gdp_cum')]
END = [('市場消費', 'market_consumption_money_real_2055'), ('帰属家賃', 'owner_service_real_2055'),
       ('総消費', 'total_consumption_real_2055'), ('現金所得', 'cash_income_real_2055'),
       ('総可処分所得', 'disposable_total_real_2055'), ('貯蓄', 'saving_total_real_2055'),
       ('住宅投資', 'housing_investment_real_2055'), ('企業投資', 'firm_investment_real_2055'), ('実質GDP', 'real_gdp_2055'),
       ('家計預金', 'hh_deposit_close_2055'), ('政府債務（名目）', 'government_debt_2055'),
       ('家計借入残高', 'loans_hh_close_2055'), ('企業借入残高', 'loans_nfc_close_2055'),
       ('市場消費性向', 'market_propensity_2055'), ('供給制約の配分率', 'ration_scale_2055')]


def block(title, a, b, items, cases=CASES, level=False):
    L.extend(['### ' + title, ''])
    rows = []
    for name, col in items:
        s = S.loc[a].reindex(cases)[col] - (0 if level else S.loc[b].reindex(cases)[col])
        digits = 4 if col.startswith(('market_propensity', 'ration_scale')) else 1
        rows.append([name] + [num(x, not level, digits) for x in s])
    table(['項目'] + [LABEL[c] for c in cases], rows)


L += ['# M-25f補完（i039）Comparison', '',
      '単位は兆円。実質値はモデルの実質値。累計は2027〜2055年度。実装者の自己集計で、独立検算ではない。', '',
      '- **CAL / HS**：固定対照（0e8087c2、246be8c8の原本を再利用。再実行していない）。',
      '- **SP**：研究実装 SEPARATE（現金と市場消費性向を基準年の比率で固定し、帰属家賃は非現金の両建て）。',
      '- **PR**：分離感度。市場消費性向だけを固定。', '- **CA**：分離感度。現金・非現金の分け方だけを固定。',
      '- 平穏ケースは SPC・PRC・CAC・HSC・CALC。', '',
      '## 1. 要因の分離（−0.5%、SQ）', '',
      '市場消費の差は「行動規則（所得と性向から決まる希望額）」と「供給制約（配分で買えなかった額）」に分ける。',
      '市場消費 ＝ 希望額 − 配分で削られた額（価格補正前の内訳のため、名目/デフレーターで集計）。', '']
for g, suffix in (('複合ショック', ''), ('平穏', 'C')):
    L.extend(['### ' + g, ''])
    rows = []
    for v in ('CAL', 'HS', 'PR', 'CA', 'SP'):
        r = S.loc[(v + suffix, 'M05_SQ')]
        rows.append([v, num(r.market_propensity_2055, digits=4), num(r.cash_income_real_2055),
                     num(r.desired_market_real_cum), num(r.rationed_market_real_cum), num(r.market_consumption_money_real_cum),
                     num(r.market_consumption_money_real_2055)])
    table(['版', '性向2055', '現金所得2055', '希望消費累計', '配分削減累計', '市場消費累計', '市場消費2055'], rows)
L += ['## 2. SP − HS（修正の効果）', '']
for g, suffix in (('複合ショック', ''), ('平穏', 'C')):
    block(g + '・累計', 'SP' + suffix, 'HS' + suffix, CUM)
    block(g + '・2055年度', 'SP' + suffix, 'HS' + suffix, END)
L += ['## 3. SP − CAL', '', 'CALは住宅の対象範囲がHS以前の候補。両者の差は住宅の範囲修正と本修正の両方を含む。', '']
for g, suffix in (('複合ショック', ''), ('平穏', 'C')):
    block(g + '・累計', 'SP' + suffix, 'CAL' + suffix, CUM)
    block(g + '・2055年度', 'SP' + suffix, 'CAL' + suffix, END)
L += ['## 4. SPの水準', '']
for g, suffix in (('複合ショック', ''), ('平穏', 'C')):
    block(g + '・累計', 'SP' + suffix, None, CUM, level=True)
    block(g + '・2055年度', 'SP' + suffix, None, END, level=True)
L += ['## 5. 分離感度（−0.5%、HSとの差）', '']
for g, suffix in (('複合ショック', ''), ('平穏', 'C')):
    for v in ('PR', 'CA', 'SP'):
        block('%s：%s − HS' % (g, v), v + suffix, 'HS' + suffix, CUM[:5] + CUM[7:9] + CUM[10:], cases=M05)
L += ['## 6. 政策差（対SQ）と順位の感度', '']
order = ['CAL', 'HS', 'PR', 'CA', 'SP', 'CALC', 'HSC', 'PRC', 'CAC', 'SPC']
for col, name in (('real_gdp_cum_vs_SQ', '実質GDP累計'), ('market_consumption_money_real_cum_vs_SQ', '市場消費累計'),
                  ('total_consumption_real_cum_vs_SQ', '総消費累計'), ('firm_investment_real_cum_vs_SQ', '企業投資累計'),
                  ('government_debt_2055_vs_SQ', '政府債務2055')):
    L.extend(['### ' + name, ''])
    t = V.pivot_table(index=['growth', 'policy'], columns='variant', values=col)
    for part in (order[:5], order[5:]):
        cols = [x for x in part if x in t]
        table(['条件'] + cols, [[('0% ' if g == 'ZERO' else '-0.5% ') + p] + [num(t.loc[(g, p), x], True) if (g, p) in t.index else '-' for x in cols]
                              for g, p in [('ZERO', 'F'), ('ZERO', 'N3'), ('M05', 'F'), ('M05', 'N3')]])
L.extend(['### 順位（指標が大きい順。政府債務は小さい順）', ''])
rows = []
for v in order:
    for g in ('ZERO', 'M05'):
        if any((v, g + '_' + p) not in S.index for p in ('SQ', 'F', 'N3')):
            continue
        r = [v + (' 0%' if g == 'ZERO' else ' -0.5%')]
        for col, rev in (('real_gdp_cum', True), ('market_consumption_money_real_cum', True), ('total_consumption_real_cum', True),
                         ('government_debt_2055', False)):
            vals = {p: S.loc[(v, g + '_' + p)][col] for p in ('SQ', 'F', 'N3')}
            r.append(' > '.join(sorted(vals, key=vals.get, reverse=rev)))
        rows.append(r)
table(['版・成長', '実質GDP', '市場消費', '総消費', '政府債務'], rows)
L += ['## 7. 年次（−0.5% SQ 複合）', '', '全ケース・全年度・全項目は results/Annual.csv。', '']
years = [2027, 2028, 2030, 2035, 2040, 2045, 2050, 2055]
for name, col, digits in (('市場消費性向', 'market_propensity', 4), ('現金所得', 'cash_income_real', 1),
                          ('市場消費', 'market_consumption_money_real', 1), ('帰属家賃', 'owner_service_real', 1),
                          ('総消費', 'total_consumption_real', 1), ('総可処分所得', 'disposable_total_real', 1),
                          ('貯蓄', 'saving_total_real', 1), ('家計預金（名目）', 'hh_deposit_close', 1),
                          ('住宅投資', 'housing_investment_real', 1), ('企業投資', 'firm_investment_real', 1),
                          ('実質GDP', 'real_gdp', 1), ('政府債務（名目）', 'government_debt', 1),
                          ('民間借入残高（名目）', 'private_credit_close', 1)):
    L.extend(['### ' + name, ''])
    rows = []
    for v in ('CAL', 'HS', 'SP'):
        d = A[(A.variant == v) & (A.case == 'M05_SQ')].set_index('year')
        rows.append([v] + [num(d[col].get(y, float('nan')), digits=digits) for y in years])
    table(['版'] + [str(y) for y in years], rows)
md.write_text('\n'.join(L), encoding='utf-8')
print(len(L), 'lines')
