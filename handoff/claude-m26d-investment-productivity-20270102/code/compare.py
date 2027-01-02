#!/usr/bin/env python3
"""compare.py <runs> <originals> <out>: levels, differences, policy gaps, annual series and switch interactions.

OFF = M-25f fixed originals, SAIDX = M-26b fixed originals, M26C = M-26c integrated candidate (fixed originals),
BASE = research baseline after the M-26c ruling (SAIDX + capital elasticity + shortage premium 0.35), ALL = BASE +
backlog 0.8 + wage 0.15 + labour saving 0.5.  *_real = constant-price volume or nominal / deflator (trillion yen)."""
import csv
import math
import sys
from pathlib import Path

csv.field_size_limit(10**9)
runs, fixed, out = [Path(a) for a in sys.argv[1:4]]
CASES = ['%s_%s_%s' % (a, b, c) for a in ('DF', 'DFC') for b in ('M05', 'ZERO') for c in ('SQ', 'F', 'N3')]
PREFIX = dict(BASE='B', ALL='C', BACKLOG='Sb', WAGE='Sw', SAVE='Ss', SAVE_NOPROD='Sn', PRICE='Sp', ALL_PRICE='Cp',
              BACKLOG_WAGE='Pbw', BACKLOG_SAVE='Pbs', WAGE_SAVE='Pws', ALL_NOPAY='Cn', BACKLOG_05='b05',
              BACKLOG_10='b10', WAGE_009='w09', WAGE_033='w33', SAVE_025='t025', SAVE_10='t10', RHO_025='r025',
              RHO_040='r040', PHIMAX_005='h05', PHIMAX_020='h20', DELTA_010='d10', DELTA_0315='d315', ALL_K0='k0',
              ALL_K10='k10')


def load(d, name):
    return {int(r['year']): r for r in csv.DictReader(open(d / (name + '.csv')))}


def f(r, k):
    v = r.get(k, '')
    return float(v) if v not in ('', None) else 0.0


def series(d):
    k, v, c = load(d, 'Kernel_ON_Annual'), load(d, 'Volume_Measure_Annual'), load(d, 'Credit_Annual')
    inv = load(d, 'Investment_Price_Annual')
    fis = {int(r['year']): r for r in csv.DictReader(open(d / 'Kernel_ON_Fiscal.csv'))
           if r['scope'] == 'GENERAL_GOVERNMENT'}
    res = {}
    for y in range(2027, 2056):
        r, g, p, vv, cr, i = k[y], fis[y], f(k[y], 'defl'), v[y], c[y], inv[y]
        labour = f(r, 'b10_labor') / 1e6
        gdp = f(vv, 'real_gdp_constant_price')
        wanted = f(i, 'firm_real_wanted_replacement') + f(i, 'firm_real_wanted_expansion')
        res[y] = dict(
            real_gdp=gdp, nominal_gdp=f(r, 'gdp_nominal'), price_level=p, capacity=f(r, 'capacity'),
            utilisation=f(r, 'real_volume') / f(r, 'capacity'),
            unmet_volume=max(0.0, f(r, 'desired_volume') - f(r, 'real_volume')),
            desired_volume=f(r, 'desired_volume'), market_consumption=f(vv, 'market_volume_constant_price'),
            household_disposable_real=f(r, 'HH_disposable') / p, household_consumption_demand_real=f(r, 'HH_C_desired') / p,
            wage_bill_real=f(r, 'wage_bill') / p, real_wage_per_worker=f(r, 'wage_bill') / p / labour,
            labour_productivity=gdp / labour, labour=labour,
            investment_wanted_real=wanted, investment_placed_real=f(i, 'firm_real_financed'),
            investment_delivered_real=f(i, 'firm_real_formation'),
            investment_undelivered_real=f(i, 'firm_real_financed') - f(i, 'firm_real_formation'),
            replacement_wanted_real=f(i, 'firm_real_wanted_replacement'),
            expansion_wanted_real=f(i, 'firm_real_wanted_expansion'),
            backlog_carried=f(r, 'M26D_backlog_carried'), cancelled=f(r, 'M26D_cancelled'),
            labour_saving_delivered=f(r, 'M26D_ls_delivered'), labour_saving_stock=f(r, 'M26D_ls_stock'),
            augmentation=f(r, 'M26D_augmentation'), wage_premium=f(r, 'M26D_wage_premium'),
            shortage=f(r, 'M26D_shortage'),
            productive_capital=sum(f(r, 'm25e_%s_close' % a) for a in 'BNG'), target_capital=f(r, 'M25C_target'),
            nfc_operating_surplus_real=f(r, 'os_nfc') / p, nfc_deposits=f(r, 'DEP_NFC'), nfc_loans=f(r, 'LOAN_L_NFC'),
            credit_request_nfc=f(cr, 'demand_nfc'), credit_executed_nfc=f(cr, 'executed_nfc'),
            government_primary_balance=f(g, 'pb'), government_debt=f(g, 'debt_close'),
            demand_constrained=int(f(r, 'real_volume') < f(r, 'capacity') - 1e-6))
    return res


STOCK = ('price_level', 'capacity', 'utilisation', 'real_wage_per_worker', 'labour_productivity', 'labour',
         'labour_saving_stock', 'augmentation', 'wage_premium', 'shortage', 'productive_capital', 'target_capital',
         'nfc_deposits', 'nfc_loans', 'government_debt')


def row(s):
    d = {}
    for name in s[2027]:
        if name == 'demand_constrained':
            d['demand_constrained_years'] = sum(s[y][name] for y in s)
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


def collect():
    data = {}
    for c in CASES:
        data['OFF', c] = series(fixed / 'fixed' / c)
        data['SAIDX', c] = series(fixed / 'saidx' / c)
        if (fixed / 'm26ccand' / c).exists():
            data['M26C', c] = series(fixed / 'm26ccand' / c)
        for label, p in PREFIX.items():
            d = runs / ('X_%s_%s' % (p, c))
            if (d / 'Volume_Measure_Annual.csv').exists():
                data[label, c] = series(d)
    return data


def main():
    out.mkdir(exist_ok=True)
    data = collect()
    levels = {k: row(s) for k, s in data.items()}
    write('Levels.csv', [dict(case=c, variant=v, **r) for (v, c), r in levels.items()])
    diff = [dict(case=c, comparison=v + ' minus BASE', **{k: r[k] - levels['BASE', c][k] for k in r})
            for (v, c), r in levels.items() if v != 'BASE']
    write('Variant_minus_Baseline.csv', diff)
    write('Policy_minus_SQ.csv', [dict(environment=c[:-len(p) - 1], policy=p, variant=v,
                                       **{k: r[k] - levels[v, c[:-len(p) - 1] + '_SQ'][k] for k in r})
                                  for (v, c), r in levels.items() for p in ('F', 'N3')
                                  if c.endswith('_' + p) and (v, c[:-len(p) - 1] + '_SQ') in levels])
    write('Annual.csv', [dict(case=c, variant=v, year=y, **s[y]) for (v, c), s in data.items() for y in sorted(s)])
    # factorial decomposition of the integrated effect (cases with all pairs)
    inter = []
    for c in CASES:
        need = ['BASE', 'ALL', 'BACKLOG', 'WAGE', 'SAVE', 'BACKLOG_WAGE', 'BACKLOG_SAVE', 'WAGE_SAVE']
        if not all((v, c) in levels for v in need):
            continue
        g = {v: levels[v, c] for v in need}
        for k in g['BASE']:
            e = {v: g[v][k] - g['BASE'][k] for v in need}
            pairs = dict(backlog_x_wage=e['BACKLOG_WAGE'] - e['BACKLOG'] - e['WAGE'],
                         backlog_x_save=e['BACKLOG_SAVE'] - e['BACKLOG'] - e['SAVE'],
                         wage_x_save=e['WAGE_SAVE'] - e['WAGE'] - e['SAVE'])
            singles = e['BACKLOG'] + e['WAGE'] + e['SAVE']
            inter.append(dict(case=c, metric=k, integrated=e['ALL'], backlog=e['BACKLOG'], wage=e['WAGE'],
                              save=e['SAVE'], **pairs,
                              three_way=e['ALL'] - singles - math.fsum(pairs.values())))
    if inter:
        write('Switch_Interaction.csv', inter)
    print('variants', len(data), sorted({v for v, _ in data}))


if __name__ == '__main__':
    main()
