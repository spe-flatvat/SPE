#!/usr/bin/env python3
"""write_comparison.py <out dir> <Comparison.md>  -- build Comparison.md tables from the result CSVs (no hand-typed numbers)."""
import sys
from pathlib import Path

import pandas as pd

out, md = Path(sys.argv[1]), Path(sys.argv[2])
cmp_ = out / 'cmp'
levels = pd.read_csv(cmp_ / 'Levels.csv')
diff = pd.read_csv(cmp_ / 'TargetAlpha_minus_Base.csv').set_index('case')
pol = pd.read_csv(cmp_ / 'Policy_minus_SQ.csv')
shock = pd.read_csv(out / 'Shock_Response_Summary.csv', dtype={'horizon': str})
base = levels[levels.variant == 'BASE'].set_index('case')
NAMES = {'DF_M05': '複合・−0.5%', 'DF_ZERO': '複合・0%', 'DFC_M05': '平時・−0.5%', 'DFC_ZERO': '平時・0%'}


def label(case):
    env, p = case.rsplit('_', 1)
    return '%s %s' % (NAMES[env], p)


def table(head, rows):
    return ['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)] + ['| ' + ' | '.join(r) + ' |' for r in rows]


def n(x, d=1, sign=False):
    if abs(x) < 0.5 * 10 ** -d:
        x = 0.0
    return format(x, ('+' if sign and x != 0 else '') + ',.%df' % d)


L = ['# M-26a 比較', '',
     '単位は兆円。2027〜2055年度。GDPと市場消費は固定価格数量、「換算」は名目値をGDPデフレーターで割った値。',
     '「複合」はDF、「平時」はDFC。非労働成長は0%と−0.5%。全指標と年次経路は`results/`のCSV。', '',
     '## 1. 基準12ケース：2055年度の値', '']
L += table(['ケース', '実質GDP', '名目GDP', '可処分所得(換算)', '市場消費', '企業収益(換算)', '能力', '稼働率', '就業者1人当たり実質GDP(万円)', '政府債務(名目)'],
           [[label(c), n(r.real_gdp_2055), n(r.nominal_gdp_2055), n(r.household_disposable_deflated_2055), n(r.market_consumption_2055),
             n(r.operating_surplus_deflated_2055), n(r.capacity_2055), n(100 * r.utilisation_2055) + '%',
             n(r.output_per_worker_2055 * 1e8, 0), n(r.government_debt_2055, 0)] for c, r in base.iterrows()])
L += ['', '## 2. 基準12ケース：29年累計の投資と借入', '']
L += table(['ケース', '更新希望(換算)', '拡張希望(換算)', '企業の納入投資(換算)', '未納入(換算)', '復旧', '借入申請', '実行', '返済', '需要制約の年数'],
           [[label(c), n(r.replacement_wanted_deflated_sum, 0), n(r.expansion_wanted_deflated_sum, 0),
             n(r.firm_investment_delivered_deflated_sum, 0), n(r.rationed_firm_investment_real_sum, 0), n(r.recovery_repair_real_sum, 0),
             n(r.credit_request_nfc_sum, 0), n(r.credit_executed_nfc_sum, 0), n(r.credit_repaid_nfc_sum, 0),
             str(int(r.demand_constrained_years))] for c, r in base.iterrows()])
L += ['', '## 3. 変更候補（TARGET_ALPHA）と基準の差', '', '累計はフロー、2055はその年の差。', '']
L += table(['ケース', '実質GDP累計', '市場消費累計', '企業投資累計', '生産資本2055', '実質GDP2055', '政府債務2055', '拡張・借入'],
           [[label(c), n(r.real_gdp_sum, 1, True), n(r.market_consumption_sum, 1, True), n(r.firm_investment_real_sum, 1, True),
             n(r.productive_capital_2055, 1, True), n(r.real_gdp_2055, 2, True), n(r.government_debt_2055, 1, True), '0のまま']
            for c, r in diff.iterrows()])
L += ['', '## 4. F・N3の対SQ差（基準）', '']
items = [('実質GDP累計', 'real_gdp_sum'), ('実質GDP2055', 'real_gdp_2055'), ('名目GDP累計', 'nominal_gdp_sum'),
         ('税収累計(名目)', 'government_tax_sum'), ('F還付の現金支払累計', 'rebate_cash_paid_sum'),
         ('政府の基礎的支出累計', 'government_primary_expenditure_sum'), ('政府利払い累計', 'government_interest_paid_sum'),
         ('政府債務2055', 'government_debt_2055'), ('可処分所得累計(換算)', 'household_disposable_deflated_sum'),
         ('市場消費累計', 'market_consumption_sum'), ('賃金総額累計(換算)', 'wage_bill_deflated_sum'),
         ('企業収益累計(換算)', 'operating_surplus_deflated_sum'), ('企業投資累計', 'firm_investment_real_sum'),
         ('政府投資累計', 'government_investment_real_sum'), ('生産資本2055', 'productive_capital_2055'),
         ('NFC預金2055', 'nfc_deposits_2055'), ('借入実行累計', 'credit_executed_nfc_sum'), ('需要制約の年数', 'demand_constrained_years')]
p0 = pol[pol.variant == 'BASE'].set_index(['environment', 'policy'])
order = [(e, p) for p in ('F', 'N3') for e in NAMES]
L += table(['指標'] + ['%s %s' % (p, NAMES[e]) for e, p in order[:4]], [[t] + [n(p0.loc[o, k], 1, True) for o in order[:4]] for t, k in items])
L += ['']
L += table(['指標'] + ['%s %s' % (p, NAMES[e]) for e, p in order[4:]], [[t] + [n(p0.loc[o, k], 1, True) for o in order[4:]] for t, k in items])
L += ['',
      '- F：税収が減り可処分所得と市場消費が増える。生産はSQと同じく能力で決まるため、実質GDPはほぼ変わらない。債務と利払いは増える。',
      '- N3：増税と支出減で所得が減り、2030年前後から需要制約の年が出る。債務と利払いは減る。',
      '- 借入は全ケースで0。F・N3の差は信用経路を通らない。',
      '- これは現行実装の挙動の比較で、政策本文との照合は今回行っていない。', '',
      '## 5. 単独ショック', '',
      '全て強制的な診断値で、政策効果ではない。規模の目安：政府投資・給付の6兆は2030年の名目GDPの約0.9%、企業発注5兆は実質GDPの約0.9%。',
      'ショック年はINCが2035年（既存の所得プローブ）、他は2030年。CREDIT・OWNCASH・TFPはその年以降継続。', '']
desc = {'GOVP': '政府投資 +6兆', 'GOVM': '政府投資 −6兆', 'INC': '家計現金給付 +6兆', 'TRF': '受取先未指定の給付 +6兆', 'ORD': '企業の拡張発注 +5兆',
        'TFP': '技術水準 +1%', 'EXPD': '期待需要を希望需要基準に変更', 'CRB': '銀行承認 ×0.5', 'OWNB': '自己資金0（期首申請にも反映）',
        'OWNBCRB': '自己資金0＋承認×0.5', 'OWNI': '自己資金0（期首には未反映）'}
rows = []
for tag, text in desc.items():
    for case in ('DF_M05_SQ', 'DFC_ZERO_SQ', 'DF_ZERO_N3'):
        t = shock[(shock.shock == tag) & (shock.case == case)].set_index('horizon')
        if not len(t):
            continue
        y = '2035' if tag == 'INC' else '2030'
        nx = str(int(y) + 1)
        rows.append([text, label(case), n(t.real_gdp[y], 2, True), n(t.real_gdp[nx], 2, True), n(t.capacity[nx], 2, True),
                     n(t.real_gdp['CUM_2030_2055'], 1, True), n(t.market_consumption['CUM_2030_2055'], 1, True),
                     n(t.firm_investment_real['CUM_2030_2055'], 1, True), n(t.credit_executed['CUM_2030_2055'], 0, True)])
L += table(['ショック', 'ケース', 'GDP当年', 'GDP翌年', '能力翌年', 'GDP累計', '市場消費累計', '企業投資累計', '借入実行累計'], rows)
L += ['', '読み方：', '',
      '- SQでは需要の増加は当年のGDPを動かさない。翌年以降に上がるのは能力（資本・技術）を増やすもの。超過需要が小さい局面では、需要の減少は当年のGDPを下げる。',
      '- N3（需要不足の局面）では、政府投資・給付・企業発注が当年のGDPを増やし、翌年の期待需要と投資に伝わる。',
      '- 技術+1%は全ての接続（所得・消費・投資）を通る。N3では需要が先に拘束し、効果が小さい。',
      '- 銀行承認の半減は、申請がないため無反応。自己資金がない場合は信用条件が投資とGDPを決める。',
      '- 符号の確認は政府投資±6兆のみ。規模感度は未実施。', '']
md.write_text('\n'.join(L))
print('lines', len(L))
