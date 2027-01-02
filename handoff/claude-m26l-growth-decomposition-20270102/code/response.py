#!/usr/bin/env python3
"""response.py <prior> <runs> <out>: effect of one diagnostic shock (from 2030) on the same case without it.

Run tags are <R|P><SHOCK>_<case>.  The comparison base is the saved original of the same generation and case."""
import csv
import math
import re
import sys
from pathlib import Path

csv.field_size_limit(10**9)
PRIOR, RUNS, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
SHOCKS = {'TFP': 'technology level +1% from 2030', 'ORDER': 'business expansion order +5 trn (real) in 2030 only',
          'GOV': 'government fixed-capital order +5 trn (nominal) in 2030 only', 'WAGE': 'employee compensation +1% from 2030',
          'CASH': 'business own investment funds x0.5 from 2030', 'TFPORDER': 'TFP and ORDER together'}
YEARS = range(2027, 2056)


def read(path, name):
    return {int(r['year']): r for r in csv.DictReader(open(path / (name + '.csv')))}


def measures(path):
    K, V, I, Cr = (read(path, n) for n in ('Kernel_ON_Annual', 'Volume_Measure_Annual', 'Investment_Price_Annual', 'Credit_Annual'))
    f = lambda r, n: float(r.get(n) or 0)
    out = {}
    for y in YEARS:
        k, i = K[y], I[y]
        kp = sum(f(k, 'm25e_%s_open' % a) for a in 'BNG')
        out[y] = dict(
            real_gdp=f(V[y], 'real_gdp_constant_price'), capacity=f(k, 'capacity'), productive_capital_open=kp,
            public_capital_open=f(k, 'm25e_G_open'), business_invest_delivered=f(k, 'm25e_B_invest'),
            public_invest_delivered=f(k, 'm25e_G_invest'), wanted_replacement=f(i, 'firm_real_wanted_replacement'),
            wanted_expansion=f(i, 'firm_real_wanted_expansion'), financed=f(i, 'firm_real_financed'),
            desired_demand=f(k, 'research_desired_volume'), target_over_capital=f(k, 'M25C_target') / f(k, 'M25C_capital_for_gap'),
            return_factor=f(k, 'research_return_factor'), supply_ration_scale=f(k, 'RAT_scale'),
            deflator=f(V[y], 'deflator'), market_consumption_volume=f(V[y], 'market_volume_constant_price'),
            nominal_gdp=f(V[y], 'gdp_nominal'), disposable_income=f(V[y], 'disposable_income'),
            credit_demand_nfc=f(Cr[y], 'demand_nfc'))
    return out


annual, summary, missing = [], [], []
for folder in sorted(RUNS.glob('X_*')):
    m = re.match(r'X_([RP])(TFPORDER|TFP|ORDER|GOV|WAGE|CASH)_(.+)$', folder.name)
    if not m:
        continue
    g, shock, case = m.groups()
    if not (folder / 'Kernel_ON_Annual.csv').exists():
        missing.append(folder.name)
        continue
    base, new = measures(PRIOR / g.lower() / case), measures(folder)
    pre = max(abs(new[y][n] - base[y][n]) for y in range(2027, 2030) for n in base[y])
    assert pre < 1e-9, (folder.name, 'difference before the shock year', pre)
    for y in range(2030, 2056):
        annual.append(dict(generation=g, case=case, shock=shock, year=y,
                           **{n: new[y][n] - base[y][n] for n in base[y]}))
    for n in base[2030]:
        d = {y: new[y][n] - base[y][n] for y in range(2030, 2056)}
        pct = lambda y: 100 * d[y] / base[y][n] if base[y][n] else ''
        summary.append(dict(generation=g, case=case, shock=shock, measure=n,
                            d2030=d[2030], d2031=d[2031], d2035=d[2035], d2045=d[2045], d2055=d[2055],
                            cumulative_2030_2055=math.fsum(d.values()),
                            pct2030=pct(2030), pct2031=pct(2031), pct2035=pct(2035), pct2055=pct(2055)))
for name, data in (('Shock_Response_Annual.csv', annual), ('Shock_Response_Summary.csv', summary)):
    if data:
        with open(OUT / name, 'w', newline='', encoding='utf-8') as h:
            w = csv.DictWriter(h, fieldnames=list(data[0]), lineterminator='\n')
            w.writeheader()
            w.writerows(data)
print('runs summarised', len({(r['generation'], r['case'], r['shock']) for r in summary}), 'missing', missing)
keys = ('capacity', 'real_gdp', 'productive_capital_open', 'business_invest_delivered', 'wanted_expansion')
for r in summary:
    if r['measure'] in keys and r['case'] in ('DF_M05_SQ', 'DF_ZERO_N3'):
        print(r['generation'], r['shock'], r['case'], r['measure'][:12], '30 %.3f 31 %.3f 35 %.3f 55 %.3f cum %.1f' % (
            r['d2030'], r['d2031'], r['d2035'], r['d2055'], r['cumulative_2030_2055']))
