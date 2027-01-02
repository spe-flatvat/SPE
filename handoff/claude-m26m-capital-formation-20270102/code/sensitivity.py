#!/usr/bin/env python3
"""sensitivity.py <compare.py> <prior> <runs> <out>: elasticity and speed sensitivity on two representative cases."""
import csv
import math
import sys
from pathlib import Path

csv.field_size_limit(10**9)
CMP, PRIOR, RUNS, OUT = (Path(a) for a in sys.argv[1:5])
src = CMP.read_text()
ns = dict(csv=csv, math=math, Path=Path, PRIOR=PRIOR, RUNS=RUNS, YEARS=list(range(2027, 2056)))
exec(src[src.index('def folder(g, c, v):'):src.index('def write(name, rows):')], ns)
VARIANTS = [('OFF', 'formal'), ('SEP', 'no calibration'), ('S007', '0.07'), ('BOTH', '0.2'), ('S05', '0.5'),
            ('S10', '1.0'), ('PHI2', '0.2 / phi 0.2')]
rows = []
for g in 'RP':
    for c in ('DF_M05_SQ', 'DF_ZERO_N3'):
        off = ns['series'](g, c, 'OFF')
        for v, label in VARIANTS:
            s = ns['series'](g, c, v) if v != 'PHI2' else ns['series'](g, c, v)
            rows.append(dict(base=g, case=c, variant=v, elasticity=label, real_gdp_2055=s[-1]['real_gdp'],
                             real_gdp_2055_minus_OFF=s[-1]['real_gdp'] - off[-1]['real_gdp'],
                             real_consumption_sum_minus_OFF=math.fsum(a['real_consumption'] - b['real_consumption']
                                                                      for a, b in zip(s, off)),
                             capital_B_2055=s[-1]['capital_B'], deflator_2055=s[-1]['deflator'],
                             expansion_years=sum(a['order_wanted_expansion'] > 1e-9 for a in s),
                             uc_floor_hits=sum(a['uc_floor_hit'] == 1 for a in s)))
with open(OUT / 'Sensitivity.csv', 'w', newline='') as h:
    w = csv.DictWriter(h, fieldnames=list(rows[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(r['base'], r['case'], r['variant'], 'GDP55 %+.1f C %.0f B %.0f defl %.3f exp %d floor %d' % (
        r['real_gdp_2055_minus_OFF'], r['real_consumption_sum_minus_OFF'], r['capital_B_2055'], r['deflator_2055'],
        r['expansion_years'], r['uc_floor_hits']))
