#!/usr/bin/env python3
"""compare.py <runs> <originals> <out> -- OFF control, SAIDX control, candidate and single-switch variants.

OFF = M-25f fixed originals; SAIDX = M-26b fixed originals (conditional research baseline); CAND = SAIDX + expected
demand + shortage premium (0.35) + capital elasticity; EXPECT / TARGET / ALPHA = SAIDX plus that switch alone;
K0 / K1 = candidate with the premium 0 / 1.0.
Volumes are the engine's constant-price volumes; *_deflated = nominal / GDP deflator; the rest nominal trillion yen."""
import csv
import math
import sys
from pathlib import Path

csv.field_size_limit(10**9)
runs, fixed, out = [Path(a) for a in sys.argv[1:4]]
CASES = ['%s_%s_%s' % (a, b, c) for a in ('DF', 'DFC') for b in ('M05', 'ZERO') for c in ('SQ', 'F', 'N3')]
SINGLE = ['DF_M05_SQ', 'DF_M05_F', 'DF_M05_N3', 'DF_ZERO_N3']
PREFIX = dict(CAND='C', EXPECT='E', TARGET='T', ALPHA='A', K0='K0', K1='K1')


def load(d, name):
    return {int(r['year']): r for r in csv.DictReader(open(d / (name + '.csv')))}


def f(r, k):
    v = r.get(k, '')
    return float(v) if v not in ('', None) else 0.0


def series(d):
    k, v, c = load(d, 'Kernel_ON_Annual'), load(d, 'Volume_Measure_Annual'), load(d, 'Credit_Annual')
    fis = {int(r['year']): r for r in csv.DictReader(open(d / 'Kernel_ON_Fiscal.csv'))
           if r['scope'] == 'GENERAL_GOVERNMENT'}
    res = {}
    for y in range(2027, 2056):
        r, g, p, vv, cr = k[y], fis[y], f(k[y], 'defl'), v[y], c[y]
        capital = sum(f(r, 'm25e_%s_close' % a) for a in 'BNG')
        res[y] = dict(
            real_gdp=f(vv, 'real_gdp_constant_price'), nominal_gdp=f(r, 'gdp_nominal'), price_level=p,
            capacity=f(r, 'capacity'), desired_volume=f(r, 'desired_volume'),
            unmet_volume=max(0.0, f(r, 'desired_volume') - f(r, 'real_volume')),
            market_consumption=f(vv, 'market_volume_constant_price'),
            household_disposable_deflated=f(r, 'HH_disposable') / p,
            household_income_used_deflated=f(r, 'HH_Yd') / p, wage_bill_deflated=f(r, 'wage_bill') / p,
            expected_demand=f(r, 'F_Yexp_real'), target_capital=f(r, 'M25C_target'),
            supply_side_target=f(r, 'STRUCT_k_supply'), demand_side_target=f(r, 'STRUCT_k_demand'),
            target_gap=f(r, 'M25C_target') - f(r, 'M25C_capital_for_gap'), productive_capital=capital,
            replacement_wanted_deflated=f(r, 'F_repl_wanted') / p, expansion_wanted_deflated=f(r, 'F_exp_wanted') / p,
            firm_investment_real=f(r, 'capital_firm_real'),
            firm_investment_rationed_deflated=f(r, 'RAT_unrealised_I_firm') / p,
            credit_request_nfc=f(cr, 'demand_nfc'), credit_approved_nfc=f(cr, 'approved_nfc'),
            credit_executed_nfc=f(cr, 'executed_nfc'), nfc_loans=f(r, 'LOAN_L_NFC'), nfc_deposits=f(r, 'DEP_NFC'),
            technology=f(r, 'b10_technology'), labour=f(r, 'b10_labor') / 1e6,
            government_tax=f(g, 'tax'), government_primary_balance=f(g, 'pb'), government_debt=f(g, 'debt_close'),
            demand_constrained=int(f(r, 'real_volume') < f(r, 'capacity') - 1e-6),
            expansion_year=int(f(r, 'F_exp_wanted') > 1e-9), credit_year=int(f(cr, 'demand_nfc') > 1e-9),
            premium=f(r, 'M26C_premium'), lasting_unmet=f(r, 'M26C_lasting_unmet'))
    return res


STOCK = ('price_level', 'capacity', 'productive_capital', 'target_capital', 'supply_side_target', 'demand_side_target',
         'target_gap', 'nfc_loans', 'nfc_deposits', 'government_debt', 'technology', 'labour', 'premium', 'lasting_unmet')
COUNT = ('demand_constrained', 'expansion_year', 'credit_year')


def row(s):
    d = {}
    for name in s[2027]:
        if name in COUNT:
            d[name + 's'] = sum(s[y][name] for y in s)
        elif name in STOCK:
            d[name + '_2035'], d[name + '_2055'] = s[2035][name], s[2055][name]
        else:
            d[name + '_sum'] = math.fsum(s[y][name] for y in s)
            d[name + '_2055'] = s[2055][name]
    return d


def write(name, data):
    with open(out / name, 'w', newline='') as h:
        w = csv.DictWriter(h, fieldnames=list(data[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(data)


def main():
    out.mkdir(exist_ok=True)
    data = {}
    for c in CASES:
        data['OFF', c] = series(fixed / 'fixed' / c)
        data['SAIDX', c] = series(fixed / 'saidx' / c)
    for label, p in PREFIX.items():
        for c in CASES:
            d = runs / ('X_%s_%s' % (p, c))
            if d.exists():
                data[label, c] = series(d)
    levels = {k: row(s) for k, s in data.items()}
    write('Levels.csv', [dict(case=c, variant=v, **r) for (v, c), r in levels.items()])
    diff = []
    for (v, c), r in levels.items():
        if v == 'OFF':
            continue
        ref = levels['OFF' if v == 'SAIDX' else 'SAIDX', c]
        diff.append(dict(case=c, comparison=v + (' minus OFF' if v == 'SAIDX' else ' minus SAIDX'),
                         **{k: r[k] - ref[k] for k in r}))
    write('Variant_minus_Control.csv', diff)
    write('Policy_minus_SQ.csv', [dict(environment=c[:-len(p) - 1], policy=p, variant=v,
                                       **{k: r[k] - levels[v, c[:-len(p) - 1] + '_SQ'][k] for k in r})
                                  for (v, c), r in levels.items() for p in ('F', 'N3')
                                  if c.endswith('_' + p) and (v, c[:-len(p) - 1] + '_SQ') in levels])
    write('Annual.csv', [dict(case=c, variant=v, year=y, **s[y]) for (v, c), s in data.items() for y in sorted(s)])
    print('variants', len(data), sorted({v for v, _ in data}))


main()
