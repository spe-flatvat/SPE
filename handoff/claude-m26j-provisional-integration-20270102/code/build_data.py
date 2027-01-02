#!/usr/bin/env python3
"""build_data.py <prior> <runs> <formal.js> <candidate.js> <population.csv> <out>

Comparison data for M-26k from saved CSVs only; nothing calls the model.  <prior> is the output of
restore_generations.py (fixed originals of v7.0, M-25, R and the 0.04 control); <runs> holds the M-26j P runs.
The 19 indicators published with M-25f are recomputed from the raw files and checked against formal.js (v7.0) and
candidate.js (M-25) before anything is written.  Missing values stay empty; none is estimated."""
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

csv.field_size_limit(10**9)
PRIOR, RUNS, FORMALJS, CANDJS, POPCSV, OUT = [Path(a) for a in sys.argv[1:7]]
OUT.mkdir(parents=True, exist_ok=True)
YEARS = list(range(2027, 2056))
CASES = ['%s_%s_%s' % (a, b, c) for a in ('DF', 'DFC') for b in ('M05', 'ZERO') for c in ('SQ', 'F', 'N3')]
GENERATIONS = [
    ('v70', '正式Engine v7.0', 'formal', '公開済み正式値の原本（main、変更なし）'),
    ('m25', 'M-25研究版（v7.5候補）', 'research', 'M-25fまでの研究開発基盤'),
    ('r', 'R：裁定済み研究基準', 'research_base', '独立検算待ち機能はOFF（価格調整速度0.08）'),
    ('p', 'P：暫定統合比較候補', 'provisional_candidate', 'R＋価格調整速度0.26＋TAXREAL＋DEFLHIST＋WEDGE_SUPPLY。独立検算前'),
    ('k04', '対照：Rの価格調整速度0.04', 'control', '代表3ケースのみ'),
]
RISK = {'DF': 'COMPOUND', 'DFC': 'NONE_PZ'}
GROWTH = {'M05': -0.005, 'ZERO': 0.0}


def case_keys(case):
    a, b, c = case.split('_')
    return RISK[a], GROWTH[b], c


def load(path):
    with open(path, newline='', encoding='utf-8-sig') as h:
        return list(csv.DictReader(h))


def by_year(path):
    res = {}
    for r in load(path):
        y = int(r['year'])
        assert y not in res, (path, y)
        res[y] = r
    return res


def num(row, name):
    v = row.get(name, '')
    if v in (None, ''):
        return None
    x = float(v)
    return x if math.isfinite(x) else None


population = {int(r['year']): float(r['population']) for r in load(POPCSV)}


class Run:
    def __init__(self, folder):
        self.dir = folder
        self.k = by_year(folder / 'Kernel_ON_Annual.csv')
        self.v = by_year(folder / 'Volume_Measure_Annual.csv')
        self.c = by_year(folder / 'Credit_Annual.csv')
        self.i = by_year(folder / 'Investment_Price_Annual.csv')
        self.x = by_year(folder / 'External_Finance_Annual.csv')
        self.bal = {}
        for r in load(folder / 'Native_Government_Scopes.csv'):
            key = int(r['year']), r['scope']
            assert key not in self.bal, (folder, key)
            self.bal[key] = r


def mul(*a):
    return None if any(x is None for x in a) else math.prod(a)


def div(a, b):
    return None if a is None or b in (None, 0.0) else a / b


# id, label, unit, price basis, kind (flow / stock / index / ratio / level), definition group, source, formula, fn
SPEC = []


def ind(ident, label, unit, basis, kind, group, table, formula, fn):
    SPEC.append(dict(indicator=ident, label=label, unit=unit, price_basis=basis, stock_flow=kind,
                     definition_group=group, source_table=table, column_or_formula=formula, fn=fn))


def k(col):
    return lambda r, y: num(r.k[y], col)


def v(col):
    return lambda r, y: num(r.v[y], col)


def cr(col):
    return lambda r, y: num(r.c[y], col)


def iv(col):
    return lambda r, y: num(r.i[y], col)


def defl(col):
    return lambda r, y: div(num(r.k[y], col), num(r.k[y], 'defl'))


def cp(col):
    return lambda r, y: div(num(r.k[y], col), num(r.v[y], 'market_price_index'))


P19 = 'PUBLIC_M25F'
CM = 'COMMON_M26'
KA, VM, CA, IP = 'Kernel_ON_Annual', 'Volume_Measure_Annual', 'Credit_Annual', 'Investment_Price_Annual'
# --- the 19 indicators of the M-25f public comparison, same definitions
ind('real_gdp', '実質GDP（固定価格）', '兆円', '固定価格', 'flow', P19, VM, 'real_gdp_constant_price', v('real_gdp_constant_price'))
ind('household_income_real', '実質家計可処分所得（旧公表定義：GDP系物価）', '兆円', '固定価格', 'flow', P19, KA, 'HH_disposable / defl', defl('HH_disposable'))
ind('nominal_gdp', '名目GDP', '兆円', '名目', 'flow', P19, KA, 'gdp_nominal', k('gdp_nominal'))
ind('household_income', '家計可処分所得（名目・発生主義）', '兆円', '名目', 'flow', P19, KA, 'HH_disposable', k('HH_disposable'))
ind('consumption_real', '家計消費（旧公表定義：GDP系物価）', '兆円', '固定価格', 'flow', P19, KA, 'HH_consumption / defl', defl('HH_consumption'))
ind('market_consumption_real', '家計市場消費（固定価格）', '兆円', '固定価格', 'flow', P19, VM, 'market_volume_constant_price', v('market_volume_constant_price'))
ind('price_level', '物価水準 price_level', '指数', '指数', 'index', P19, KA, 'defl', k('defl'))
ind('government_debt', '政府債務', '兆円', '名目', 'stock', P19, KA, 'gg_debt', k('gg_debt'))
ind('tax_accrual', '税収（発生）', '兆円', '名目', 'flow', P19, KA, 'nominal_tax', k('nominal_tax'))
ind('social_contributions', '社会保険料', '兆円', '名目', 'flow', P19, KA, 'contributions', k('contributions'))
ind('firm_investment_real', '企業資本形成（固定価格・納入）', '兆円', '固定価格', 'flow', P19, KA, 'capital_firm_real', k('capital_firm_real'))
ind('capacity', '供給能力', '兆円', '固定価格', 'level', P19, KA, 'capacity', k('capacity'))
ind('utilization_pct', '稼働率', '%', '比率', 'ratio', P19, KA, '100 * real_volume / capacity',
    lambda r, y: mul(100.0, div(num(r.k[y], 'real_volume'), num(r.k[y], 'capacity'))))
ind('credit_execution', '企業融資実行額', '兆円', '名目', 'flow', P19, CA, 'executed_nfc', cr('executed_nfc'))
ind('nfc_credit_arrears_close', '企業借入延滞（期末）', '兆円', '名目', 'stock', P19, CA, 'arrears_nfc_close', cr('arrears_nfc_close'))
ind('nfc_writeoff', '企業債権償却', '兆円', '名目', 'flow', P19, CA, 'research_writeoff_nfc', cr('research_writeoff_nfc'))
ind('export_claim', '輸出債権（期末）', '兆円', '名目', 'stock', P19, 'External_Finance_Annual', 'closing_export_claim',
    lambda r, y: num(r.x[y], 'closing_export_claim'))
ind('real_gdp_per_person_yen', '1人当たり実質GDP', '円', '固定価格', 'level', P19, VM, 'real_gdp_constant_price * 1e12 / 人口',
    lambda r, y: div(mul(num(r.v[y], 'real_gdp_constant_price'), 1e12), population[y]))
ind('general_government_balance', '一般政府収支', '兆円', '名目', 'flow', P19, 'Native_Government_Scopes',
    'balance（CENTRAL+LOCAL+SOCIAL_SECURITY）',
    lambda r, y: math.fsum(float(r.bal[y, s]['balance']) for s in ('CENTRAL', 'LOCAL', 'SOCIAL_SECURITY')))
# --- common definitions adopted or prepared in M-26 (recomputed with one formula for every generation)
ind('real_gdp_invprice_reference', '実質GDP（投資財価格調整の参考値）', '兆円', '固定価格', 'flow', CM, VM + ' / ' + KA + ' / ' + IP,
    'real_gdp_constant_price - (I_firm / defl - firm_real_formation)',
    lambda r, y: None if None in (num(r.v[y], 'real_gdp_constant_price'), defl('I_firm')(r, y), iv('firm_real_formation')(r, y))
    else num(r.v[y], 'real_gdp_constant_price') - (defl('I_firm')(r, y) - iv('firm_real_formation')(r, y)))
ind('consumer_price', '消費者物価', '指数', '指数', 'index', CM, VM, 'market_price_index', v('market_price_index'))
ind('gdp_deflator_fixed', 'GDPデフレーター（固定価格系列）', '指数', '指数', 'index', CM, VM, 'gdp_deflator_constant_price', v('gdp_deflator_constant_price'))
ind('investment_price', '投資財価格', '指数', '指数', 'index', CM, IP, 'investment_price', iv('investment_price'))
ind('disposable_income_cp', '実質可処分所得（消費者物価）', '兆円', '固定価格', 'flow', CM, KA, 'HH_disposable / market_price_index', cp('HH_disposable'))
ind('wage_bill_cp', '実質賃金総額（消費者物価）', '兆円', '固定価格', 'flow', CM, KA, 'wage_bill / market_price_index', cp('wage_bill'))
ind('wage_per_worker_cp_man_yen', '1人当たり実質賃金（消費者物価）', '万円', '固定価格', 'level', CM, KA,
    'wage_bill / market_price_index / labor * 1e8', lambda r, y: mul(div(cp('wage_bill')(r, y), num(r.k[y], 'labor')), 1e8))
ind('consumption_cp', '実質家計消費（消費者物価）', '兆円', '固定価格', 'flow', CM, KA, 'HH_consumption / market_price_index', cp('HH_consumption'))
ind('labour_persons_million', '就業者数', '百万人', '数量', 'level', CM, KA, 'labor / 1e6', lambda r, y: div(num(r.k[y], 'labor'), 1e6))
ind('capital_total', '資本ストック（全体・期末）', '兆円', '固定価格', 'stock', CM, KA, 'capital_close', k('capital_close'))
ind('capital_productive', '生産資本（B+N+G・期末）', '兆円', '固定価格', 'stock', CM, KA, 'm25e_B_close + m25e_N_close + m25e_G_close',
    lambda r, y: None if num(r.k[y], 'm25e_B_close') is None else math.fsum(num(r.k[y], 'm25e_%s_close' % a) for a in 'BNG'))
ind('investment_wanted_replacement', '更新投資の希望（発注基礎）', '兆円', '固定価格', 'flow', CM, IP, 'firm_real_wanted_replacement', iv('firm_real_wanted_replacement'))
ind('investment_wanted_expansion', '拡張投資の希望（発注基礎）', '兆円', '固定価格', 'flow', CM, IP, 'firm_real_wanted_expansion', iv('firm_real_wanted_expansion'))
ind('investment_ordered_financed', '資金手当てされた発注', '兆円', '固定価格', 'flow', CM, IP, 'firm_real_financed', iv('firm_real_financed'))
ind('investment_delivered_replacement', '更新投資の納入', '兆円', '固定価格', 'flow', CM, KA, 'capital_firm_replacement_real', k('capital_firm_replacement_real'))
ind('investment_delivered_expansion', '拡張投資の納入', '兆円', '固定価格', 'flow', CM, KA, 'capital_firm_expansion_real', k('capital_firm_expansion_real'))
ind('investment_replacement_shortfall', '更新投資の不足', '兆円', '固定価格', 'flow', CM, KA, 'capital_replacement_shortfall', k('capital_replacement_shortfall'))
ind('investment_backlog_carried', '繰越発注残', '兆円', '固定価格', 'stock', CM, KA, 'M26D_backlog_carried', k('M26D_backlog_carried'))
ind('demand_desired', '希望需要（数量）', '兆円', '固定価格', 'flow', CM, KA, 'research_desired_volume', k('research_desired_volume'))
ind('demand_realized', '実現需要（数量）', '兆円', '固定価格', 'flow', CM, KA, 'research_realized_volume', k('research_realized_volume'))
ind('demand_unmet', '未充足需要', '兆円', '固定価格', 'flow', CM, KA, 'max(0, research_desired_volume - research_realized_volume)',
    lambda r, y: None if None in (num(r.k[y], 'research_desired_volume'), num(r.k[y], 'research_realized_volume'))
    else max(0.0, num(r.k[y], 'research_desired_volume') - num(r.k[y], 'research_realized_volume')))
ind('demand_fill_pct', '需要の充足率', '%', '比率', 'ratio', CM, KA, '100 * research_realized_volume / research_desired_volume',
    lambda r, y: mul(100.0, div(num(r.k[y], 'research_realized_volume'), num(r.k[y], 'research_desired_volume'))))
ind('supply_ration_ratio', '供給配分率', '比率', '比率', 'ratio', CM, KA, 'RAT_scale', k('RAT_scale'))
ind('operating_surplus_nfc', '非金融企業の営業余剰', '兆円', '名目', 'flow', CM, KA, 'os_nfc', k('os_nfc'))
ind('operating_surplus_fin', '金融機関の営業余剰', '兆円', '名目', 'flow', CM, KA, 'os_fin', k('os_fin'))
ind('credit_request_nfc', '企業信用の申請', '兆円', '名目', 'flow', CM, CA, 'demand_nfc', cr('demand_nfc'))
ind('credit_approved_nfc', '企業信用の承認', '兆円', '名目', 'flow', CM, CA, 'approved_nfc', cr('approved_nfc'))
ind('credit_repaid_nfc', '企業の元本返済', '兆円', '名目', 'flow', CM, CA, 'principal_nfc', cr('principal_nfc'))
ind('loans_nfc', '企業向け貸出残高', '兆円', '名目', 'stock', CM, KA, 'LOAN_L_NFC', k('LOAN_L_NFC'))
IDS = [s['indicator'] for s in SPEC]
assert len(IDS) == len(set(IDS))


def folder(gen, case):
    return RUNS / ('X_P_' + case) if gen == 'p' else PRIOR / gen / case


data, missing = {}, {}
for gen, *_ in GENERATIONS:
    for case in CASES:
        if not (folder(gen, case) / 'Kernel_ON_Annual.csv').exists():
            assert gen == 'k04', (gen, case)
            continue
        run = Run(folder(gen, case))
        data[gen, case] = {y: {s['indicator']: s['fn'](run, y) for s in SPEC} for y in YEARS}
        for s in SPEC:
            bad = [y for y in YEARS if data[gen, case][y][s['indicator']] is None]
            if bad:
                missing.setdefault((gen, s['indicator']), {})[case] = bad
assert sum(1 for g, _ in data if g != 'k04') == 48 and sum(1 for g, _ in data if g == 'k04') == 3

# --- verify the recomputed 19 indicators against the published / candidate values
checks = []
for gen, path in (('v70', FORMALJS), ('m25', CANDJS)):
    text = path.read_text()
    published = json.loads(text[text.index('{'):text.rindex('}') + 1])['rows']
    back = {(RISK[c.split('_')[0]], GROWTH[c.split('_')[1]], c.split('_')[2]): c for c in CASES}
    count, worst, seen = {}, {}, set()
    for row in published:
        if row['year'] not in YEARS:
            continue
        case = back[row['risk'], float(row['growth']), row['policy']]
        seen.add((case, row['year']))
        for s in SPEC:
            if s['definition_group'] != P19:
                continue
            ident = s['indicator']
            a, b = row.get(ident), data[gen, case][row['year']][ident]
            if a is None and b is None:
                continue
            assert a is not None and b is not None, (gen, case, row['year'], ident, a, b)
            count[ident] = count.get(ident, 0) + 1
            worst[ident] = max(worst.get(ident, 0.0), abs(a - b) / max(1.0, abs(a)))
    assert len(seen) == 348, (gen, len(seen))
    for ident in count:
        checks.append(dict(generation=gen, indicator=ident, values=count[ident], max_relative_difference=worst[ident],
                           reference=path.name, result='PASS' if worst[ident] <= 1e-9 else 'FAIL'))
assert all(c['result'] == 'PASS' for c in checks), [c for c in checks if c['result'] == 'FAIL']


def write(name, rows, keys=None):
    if keys is None:
        keys = []
        for r in rows:
            keys += [x for x in r if x not in keys]
    with open(OUT / name, 'w', newline='', encoding='utf-8') as h:
        w = csv.DictWriter(h, fieldnames=keys, lineterminator='\n', extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)


def keys_of(gen, case):
    risk, growth, policy = case_keys(case)
    return dict(generation=gen, case=case, policy=policy, risk=risk, growth=growth)


wide, long_rows = [], []
for (gen, case), s in data.items():
    for y in YEARS:
        wide.append(dict(keys_of(gen, case), year=y, **s[y]))
        long_rows += [dict(keys_of(gen, case), year=y, indicator=i, value=s[y][i]) for i in IDS]
write('Comparison_Annual_Wide.csv', wide)
write('Comparison_Annual_Long.csv', long_rows)

kind = {s['indicator']: s['stock_flow'] for s in SPEC}


def summary(gen, case, ident):
    s = data[gen, case]
    end = s[2055][ident]
    total = None
    if kind[ident] == 'flow' and all(s[y][ident] is not None for y in YEARS):
        total = math.fsum(s[y][ident] for y in YEARS)
    return end, total


def sub(a, b):
    return None if a is None or b is None else a - b


rows = []
for (gen, case) in data:
    sq = case[:case.rindex('_')] + '_SQ'
    for ident in IDS:
        end, total = summary(gen, case, ident)
        send, stotal = summary(gen, sq, ident) if (gen, sq) in data else (None, None)
        rows.append(dict(keys_of(gen, case), indicator=ident, value_2055=end, sum_2027_2055=total,
                         diff_vs_sq_2055=sub(end, send), diff_vs_sq_sum=sub(total, stotal)))
write('Summary_2055_and_Sums.csv', rows)

PAIRS = [('m25', 'v70'), ('r', 'v70'), ('p', 'v70'), ('r', 'm25'), ('p', 'm25'), ('p', 'r'), ('k04', 'r')]
rows = []
for a, b in PAIRS:
    for case in CASES:
        if (a, case) not in data:
            continue
        for ident in IDS:
            (ea, ta), (eb, tb) = summary(a, case, ident), summary(b, case, ident)
            rows.append(dict(generation=a, minus_generation=b, **{x: keys_of(a, case)[x] for x in ('case', 'policy', 'risk', 'growth')},
                             indicator=ident, diff_2055=sub(ea, eb), diff_sum_2027_2055=sub(ta, tb)))
write('Generation_Differences.csv', rows)

NOT_IN_ENGINE = {
    ('v70', 'capital_productive'): '正式v7.0に資本区分（B/N/G）の状態がない',
    ('v70', 'investment_backlog_carried'): '正式v7.0に発注残の繰越機能がない',
    ('m25', 'investment_backlog_carried'): 'M-25に発注残の繰越機能がない（M-26dで追加）',
}
rows = []
for (gen, ident), cases in missing.items():
    reason = NOT_IN_ENGINE.get((gen, ident))
    assert reason, ('unexplained missing value', gen, ident, sorted(cases)[:2])
    rows.append(dict(generation=gen, indicator=ident, cases=len(cases),
                     years='%d-%d' % (min(min(x) for x in cases.values()), max(max(x) for x in cases.values())), reason=reason))
write('Missing.csv', rows, ['generation', 'indicator', 'cases', 'years', 'reason'])

defs = []
for s in SPEC:
    d = {x: s[x] for x in s if x != 'fn'}
    d['sum_allowed'] = 'yes' if s['stock_flow'] == 'flow' else 'no'
    d['unavailable_in'] = ' '.join(sorted(g for g, i in missing if i == s['indicator']))
    defs.append(d)
NOTES = {
    'real_gdp': '4世代とも同じ数量測定コードの列。物価基準年と市場価格・基本価格の整理は未確認（M-26g裁定の確認事項）',
    'household_income_real': '旧公表定義（GDP系物価defl）。消費者物価版はdisposable_income_cp。混在させない',
    'consumption_real': '旧公表定義（GDP系物価defl）。消費者物価版はconsumption_cp。混在させない',
    'capacity': '年ごとの水準。累計しない',
    'investment_wanted_replacement': '発注基礎の希望。Kernelの資金計画上の希望（F_repl_wanted）とは別',
    'investment_wanted_expansion': '発注基礎の希望。納入の分類とは基準が異なる',
    'investment_delivered_replacement': '分類規則：納入のうち資金手当て済み更新額までを更新に数える',
    'investment_delivered_expansion': '分類規則：更新を超えた納入のみ拡張。0は「拡張の希望がない」ことを意味しない',
    'investment_backlog_carried': 'M-26dで追加した繰越機能の残高（R・P・対照のみ）',
    'capital_productive': 'M-25で追加した資本区分の合計（v7.0にはない）',
    'loans_nfc': '期首からの残高を含む。新規の借入実行はcredit_execution',
}
for d in defs:
    d['note'] = NOTES.get(d['indicator'], '')
write('Data_Dictionary.csv', defs)
write('Check_Against_Published.csv', checks)

gens = [dict(id=g, label=l, role=r, note=n, cases=sorted(c for gg, c in data if gg == g)) for g, l, r, n in GENERATIONS]
payload = dict(
    meta=dict(task='SPE M-26j', status='PROVISIONAL / 独立検算前 / 正式採用ではない', years=[2027, 2055],
              keys=['generation', 'policy', 'risk', 'growth', 'year'],
              risk={'NONE_PZ': '平穏', 'COMPOUND': '複合'}, growth={'0': '非労働成長0%', '-0.005': '非労働成長-0.5%'},
              missing='null は取得不能・比較不能（Missing.csv 参照）。0で置換しない'),
    generations=gens, indicators=defs,
    columns=['generation', 'policy', 'risk', 'growth', 'year'] + IDS,
    rows=[[g, case_keys(c)[2], case_keys(c)[0], case_keys(c)[1], y] + [data[g, c][y][i] for i in IDS]
          for (g, c) in data for y in YEARS])
(OUT / 'compare_data.json').write_text(json.dumps(payload, ensure_ascii=False, separators=(',', ':'), allow_nan=False) + '\n',
                                       encoding='utf-8')
print('indicators', len(IDS), 'series', len(data), 'annual rows', len(wide), 'missing', len(missing))
for gen in ('v70', 'm25'):
    print(gen, 'published check max', max(c['max_relative_difference'] for c in checks if c['generation'] == gen),
          'values', sum(c['values'] for c in checks if c['generation'] == gen))

# --- step decomposition of P - R from originals that already exist (optional 7th argument; no new runs)
if len(sys.argv) > 7:
    DIAG = Path(sys.argv[7])
    STEPS = [('R→C', 'r', 'c', 'TAXREAL＋DEFLHIST（価格調整速度0.08）'), ('R→K', 'r', 'k', '価格調整速度0.08→0.26'),
             ('C→CK', 'c', 'ck', '価格調整速度0.08→0.26（TAXREAL＋DEFLHISTあり）'), ('CK→P', 'ck', 'p', 'WEDGE_SUPPLY'),
             ('R→P', 'r', 'p', '合計')]
    extra = {}
    for gen in ('c', 'k', 'ck'):
        for case in CASES:
            if (DIAG / gen / case / 'Kernel_ON_Annual.csv').exists():
                run = Run(DIAG / gen / case)
                extra[gen, case] = {y: {s_['indicator']: s_['fn'](run, y) for s_ in SPEC} for y in YEARS}
    both = dict(data, **{}) if False else {**data, **extra}
    rows = []
    for name, a, b, label in STEPS:
        for case in CASES:
            if (a, case) not in both or (b, case) not in both:
                continue
            for ident in IDS:
                x, y_ = both[a, case][2055][ident], both[b, case][2055][ident]
                total = None
                if kind[ident] == 'flow':
                    p_ = [both[a, case][y][ident] for y in YEARS]
                    q_ = [both[b, case][y][ident] for y in YEARS]
                    if None not in p_ and None not in q_:
                        total = math.fsum(q_) - math.fsum(p_)
                rows.append(dict(step=name, change=label, **{z: keys_of(a, case)[z] for z in ('case', 'policy', 'risk', 'growth')},
                                 indicator=ident, diff_2055=sub(y_, x), diff_sum_2027_2055=total))
    write('Diagnostic_Steps.csv', rows)
    print('diagnostic series', sorted({g for g, _ in extra}), len(extra))
