#!/usr/bin/env python3
"""compare.py <prior> <runs> <decompose.py> <out>: annual comparison, 2055 summary and GDP decomposition of the
OFF (reused fixed originals), SEP, CAL and BOTH runs for R and P, 12 cases, 2027-2055.  No model run."""
import csv
import math
import sys
from pathlib import Path

csv.field_size_limit(10**9)
PRIOR, RUNS, DEC, OUT = (Path(a) for a in sys.argv[1:5])
OUT.mkdir(parents=True, exist_ok=True)
CASES = ['%s_%s_%s' % (a, b, c) for a in ('DF', 'DFC') for b in ('M05', 'ZERO') for c in ('SQ', 'F', 'N3')]
VARIANTS = ('OFF', 'SEP', 'CAL', 'BOTH')
YEARS = list(range(2027, 2056))


def folder(g, c, v):
    return PRIOR / g.lower() / c if v == 'OFF' else RUNS / ('X_%s_%s_%s' % (g, c, v))


def table(d, name, key='year'):
    out = {}
    for r in csv.DictReader(open(d / (name + '.csv'))):
        try:
            out[int(float(r[key]))] = r
        except ValueError:
            pass
    return out


def num(row, name, default=float('nan')):
    x = row.get(name, '')
    return float(x) if x not in ('', None) else default


def series(g, c, v):
    d = folder(g, c, v)
    k, m = table(d, 'Kernel_ON_Annual'), table(d, 'Volume_Measure_Annual')
    i, f = table(d, 'Investment_Price_Annual'), table(d, 'Corporate_Funding_Plan')
    debt = {}
    for r in csv.DictReader(open(d / 'Debt_Roll_Annual.csv')):
        if r.get('fiscal_debt_close') or r.get('gov_liability_close'):
            debt[int(float(r['year']))] = float(r['gov_liability_close'] or r['fiscal_debt_close'])
    rows = []
    for y in YEARS:
        a, b, n, h = k[y], m[y], i[y], f[y]
        defl, price = num(b, 'gdp_deflator_constant_price'), num(n, 'investment_price')
        priv = v in ('SEP', 'BOTH')
        rows.append(dict(
            base=g, case=c, variant=v, year=y,
            real_gdp=num(b, 'real_gdp_constant_price'), nominal_gdp=num(b, 'gdp_nominal'),
            capacity=num(a, 'capacity'), utilisation=num(b, 'real_gdp_constant_price') / num(a, 'capacity'),
            desired_volume=num(a, 'desired_real'), expected_demand=num(a, 'M25C_expected_demand'),
            excess_desired_share=num(a, 'desired_real') / num(b, 'real_gdp_constant_price') - 1,
            real_consumption=num(a, 'HH_consumption') / num(a, 'defl'),
            real_market_consumption=num(a, 'HH_market_consumption') / num(a, 'defl'),
            real_disposable_income=num(b, 'disposable_income') / defl,
            deflator=defl, investment_price=price,
            real_operating_surplus_nfc=num(a, 'os_nfc') / num(a, 'defl'),
            target_ratio=num(a, 'M26M_ratio', num(a, 'STRUCT_ratio')),
            target_scope='business_B' if priv else 'B+N+G',
            target_capital=num(a, 'M26M_target', num(a, 'M25C_target')),
            gap_capital=num(a, 'M25C_capital_for_gap'),
            capital_B=num(a, 'm25e_B_open'), capital_N=num(a, 'm25e_N_open'), capital_H=num(a, 'm25e_H_open'),
            capital_G=num(a, 'm25e_G_open'), depreciation_B=num(a, 'm25e_B_dep'), depreciation_G=num(a, 'm25e_G_dep'),
            investment_B=num(a, 'm25e_B_invest'), investment_G=num(a, 'm25e_G_invest'),
            order_wanted_replacement=num(n, 'firm_real_wanted_replacement'),
            order_wanted_expansion=num(n, 'firm_real_wanted_expansion'),
            order_financed=num(n, 'firm_real_financed'), delivered=num(n, 'firm_real_formation'),
            delivered_replacement=num(n, 'replacement'), delivered_expansion=num(n, 'expansion'),
            order_backlog_open=num(a, 'M26D_backlog_open'),
            internal_funds=num(h, 'investment_self_funds'), nfc_deposit_close=num(h, 'deposit_close'),
            credit_request=num(h, 'credit_request'), credit_approval=num(h, 'credit_approval'),
            credit_executed=num(h, 'credit_executed'),
            government_debt=debt.get(y, float('nan')),
            user_cost=num(a, 'M26M_user_cost'), uc_floor_hit=num(a, 'M26M_uc_floor_hit')))
    return rows


def write(name, rows):
    with open(OUT / name, 'w', newline='', encoding='utf-8') as h:
        w = csv.DictWriter(h, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


S = {(g, c, v): series(g, c, v) for g in 'RP' for c in CASES for v in VARIANTS}
annual = [r for key in S for r in S[key]]
write('Annual_Comparison.csv', [{k: ('%.10g' % x if isinstance(x, float) else x) for k, x in r.items()}
                                for r in annual])

LEVELS = ['real_gdp', 'nominal_gdp', 'capacity', 'real_consumption', 'real_disposable_income', 'deflator', 'capital_B',
          'capital_G', 'government_debt', 'real_operating_surplus_nfc']
FLOWS = ['real_gdp', 'real_consumption', 'delivered', 'delivered_expansion', 'order_wanted_expansion',
         'credit_request', 'credit_executed', 'investment_B']
summary = []
for (g, c, v), rows in S.items():
    off = S[g, c, 'OFF']
    r = dict(base=g, case=c, variant=v)
    for n in LEVELS:
        r[n + '_2055'] = rows[-1][n]
        r[n + '_2055_minus_OFF'] = rows[-1][n] - off[-1][n]
    for n in FLOWS:
        total = math.fsum(x[n] for x in rows)
        r[n + '_sum'] = total
        r[n + '_sum_minus_OFF'] = total - math.fsum(x[n] for x in off)
    r.update(expansion_years=sum(x['order_wanted_expansion'] > 1e-9 for x in rows),
             utilisation_min=min(x['utilisation'] for x in rows),
             excess_desired_mean=math.fsum(x['excess_desired_share'] for x in rows) / len(rows),
             B_output_2055=rows[-1]['capital_B'] / rows[-1]['capacity'],
             real_gdp_min_minus_OFF=min(a['real_gdp'] - b['real_gdp'] for a, b in zip(rows, off)),
             consumption_years_below_OFF=sum(a['real_consumption'] < b['real_consumption'] - 1e-6
                                             for a, b in zip(rows, off)),
             max_deflator_growth=max(b['deflator'] / a['deflator'] - 1 for a, b in zip(rows, rows[1:])))
    summary.append({k: ('%.10g' % x if isinstance(x, float) else x) for k, x in r.items()})
write('Summary.csv', summary)

# --- decomposition: reuse the M-26l functions (production formula identical) ---
src = DEC.read_text()
ns = {'__name__': 'dec', '__file__': str(DEC)}
head = src[:src.index("label = dict(PARTS)")]
sys.argv = ['decompose.py', str(PRIOR), str(OUT)]
exec(compile(head, str(DEC), 'exec'), ns)
label = dict(ns['PARTS'])
period, worst = {}, dict(capacity_formula=0.0, capital_roll=0.0, residual=0.0)
for (g, c, v) in S:
    d = folder(g, c, v)
    ns['read'] = lambda _g, _c, name, d=d: table(d, name)
    s = ns['state'](g, c)
    worst['capacity_formula'] = max(worst['capacity_formula'], max(z['err'] for z in s.values()))
    worst['capital_roll'] = max(worst['capital_roll'], max(z['roll'] for z in s.values()))
    total = dict.fromkeys(label, 0.0)
    for y in YEARS[1:]:
        out, res = ns['step'](s[y - 1], s[y])
        worst['residual'] = max(worst['residual'], abs(res))
        for n in label:
            total[n] += out[n]
    period[g, c, v] = dict(total=total, y27=s[2027]['Y'], y55=s[2055]['Y'])
rows = []
for (g, c, v), p in period.items():
    if v == 'OFF':
        continue
    q = period[g, c, 'OFF']
    d = math.log(p['y55'] / q['y55'])
    scale = (p['y55'] - q['y55']) / d if abs(d) > 1e-12 else q['y55']
    parts = {n: p['total'][n] - q['total'][n] for n in label}
    parts['gap_2027'] = math.log(p['y27'] / q['y27'])
    for n, x in parts.items():
        rows.append(dict(base=g, case=c, variant=v, component=n, label=label.get(n, '2027年度の水準差'),
                         log_points=100 * x, trillion_yen=scale * x))
    rows.append(dict(base=g, case=c, variant=v, component='total', label='合計（2055年度の実質GDP差）',
                     log_points=100 * d, trillion_yen=p['y55'] - q['y55']))
write('Gap_vs_OFF.csv', rows)
assert worst['capacity_formula'] < 1e-9 and worst['residual'] < 1e-9, worst
print('series', len(S), 'annual rows', len(annual), 'worst', worst)
