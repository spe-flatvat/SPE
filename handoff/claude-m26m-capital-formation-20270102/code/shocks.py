#!/usr/bin/env python3
"""shocks.py <prior> <runs> <M-26l response.py> <M-26l Shock_Response_Summary.csv> <out>
Effect of one diagnostic shock (from 2030) on the same variant without it.  The measures are those of M-26l (function
read unchanged).  Rows for ORDER / GOV / WAGE without M-26m switches are copied from the fixed M-26l results."""
import csv
import math
import sys
from pathlib import Path

csv.field_size_limit(10**9)
PRIOR, RUNS, RESP, OLD, OUT = (Path(a) for a in sys.argv[1:6])
src = RESP.read_text()
ns = {}
exec(src[src.index('SHOCKS = '):src.index('annual, summary, missing')], dict(csv=csv, math=math), ns)
g = dict(csv=csv, math=math, YEARS=range(2027, 2056))
exec(src[src.index('def read(path, name):'):src.index('annual, summary, missing')], g)
measures = g['measures']
annual, summary = [], []
for folder in sorted(RUNS.glob('X_*')):
    parts = folder.name.split('_')
    if not parts[-1] in ('ORDER', 'GOV', 'WAGE', 'UC'):
        continue
    base_id, variant, shock = parts[1], parts[-2], parts[-1]
    case = '_'.join(parts[2:-2])
    base = measures(PRIOR / base_id.lower() / case if variant == 'OFF' else RUNS / ('X_%s_%s_%s' % (base_id, case, variant)))
    new = measures(folder)
    pre = max(abs(new[y][n] - base[y][n]) for y in range(2027, 2030) for n in base[y])
    assert pre < 1e-9, (folder.name, 'difference before the shock year', pre)
    for y in range(2030, 2056):
        annual.append(dict(base=base_id, case=case, variant=variant, shock=shock, year=y,
                           **{n: new[y][n] - base[y][n] for n in base[y]}))
    for n in base[2030]:
        d = {y: new[y][n] - base[y][n] for y in range(2030, 2056)}
        summary.append(dict(base=base_id, case=case, variant=variant, shock=shock, measure=n, d2030=d[2030],
                            d2031=d[2031], d2035=d[2035], d2055=d[2055], cumulative_2030_2055=math.fsum(d.values()),
                            source='M-26m run'))
cases = {(r['base'], r['case']) for r in summary}
for r in csv.DictReader(open(OLD)):
    if (r['generation'], r['case']) in cases and r['shock'] in ('ORDER', 'GOV', 'WAGE'):
        summary.append(dict(base=r['generation'], case=r['case'], variant='OFF', shock=r['shock'], measure=r['measure'],
                            d2030=float(r['d2030']), d2031=float(r['d2031']), d2035=float(r['d2035']),
                            d2055=float(r['d2055']), cumulative_2030_2055=float(r['cumulative_2030_2055']),
                            source='M-26l fixed result'))
for name, data in (('Shock_Response_Annual.csv', annual), ('Shock_Response_Summary.csv', summary)):
    with open(OUT / name, 'w', newline='', encoding='utf-8') as h:
        w = csv.DictWriter(h, fieldnames=list(data[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(data)
S = {(r['base'], r['case'], r['variant'], r['shock'], r['measure']): r for r in summary}
for b in 'RP':
    for case in ('DF_M05_SQ', 'DF_ZERO_N3'):
        for shock in ('ORDER', 'GOV', 'WAGE', 'UC'):
            for v in ('OFF', 'SEP', 'CAL', 'BOTH'):
                r = S.get((b, case, v, shock, 'real_gdp'))
                if r:
                    k = S[b, case, v, shock, 'productive_capital_open']
                    p = S[b, case, v, shock, 'business_invest_delivered']
                    m = S[b, case, v, shock, 'market_consumption_volume']
                    print(b, case, shock, v, 'GDP 30 %.2f 35 %.2f 55 %.2f | K55 %.2f | Binv30 %.2f cum %.1f | Ccum %.1f' % (
                        r['d2030'], r['d2035'], r['d2055'], k['d2055'], p['d2030'], p['cumulative_2030_2055'],
                        m['cumulative_2030_2055']))
