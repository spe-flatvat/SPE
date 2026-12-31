"""How far the rerun is from the preserved originals.  Usage: diffprofile.py <candidate> <rerun runs> <fixed raw> <out>"""
import sys, re
from pathlib import Path
import numpy as np, pandas as pd
CAND, RUNS, FIXED, OUT = (Path(a) for a in sys.argv[1:5])
CASES = ['ZERO_SQ', 'ZERO_F', 'ZERO_N3', 'M05_SQ', 'M05_F', 'M05_N3']
rows = []
for c in CASES:
    first_any, first_big, mx = None, None, 0.0
    for p in sorted((FIXED / f'X_{c}').glob('*.csv')):
        x = RUNS / f'X_{c}' / p.name
        if x.read_bytes() == p.read_bytes():
            continue
        u, v = pd.read_csv(x), pd.read_csv(p)
        if 'year' not in u or u.shape != v.shape or not (u.year.values == v.year.values).all():
            continue
        for k in u.columns:
            if k != 'year' and pd.api.types.is_float_dtype(u[k]) and pd.api.types.is_float_dtype(v[k]):
                d = (u[k] - v[k]).abs()
                if (d > 0).any():
                    y = int(u.year[d > 0].min()); first_any = y if first_any is None else min(first_any, y)
                if (d > 1e-6).any():
                    y = int(u.year[d > 1e-6].min()); first_big = y if first_big is None else min(first_big, y)
    a = pd.read_csv(OUT / 'Annual_Independent.csv'); pub = pd.read_csv(CAND / 'data/Annual.csv')
    g = -0.005 if c.startswith('M05') else 0.0; pol = c.split('_')[1]
    a = a[(a.growth == g) & (a.policy == pol)].set_index('year'); q = pub[(pub.growth == g) & (pub.policy == pol)].set_index('year')
    for m in ['real_gdp', 'nominal_gdp', 'household_income', 'consumption_real', 'firm_investment_real', 'export_claim']:
        d = (a[m] - q[m]).abs(); rel = (d / q[m].abs().where(q[m].abs() > 1)).max()
        rows.append(dict(case=c, metric=m, first_float_difference_year=first_any or '', first_difference_over_1e6_year=first_big or '',
                         max_abs_trillion_yen=d.max(), max_relative=rel if d.max() else 0.0))
t = pd.DataFrame(rows); t.to_csv(OUT / 'Difference_Profile.csv', index=False, float_format='%.6e')
print(t.groupby('case', sort=False).agg(first=('first_float_difference_year', 'first'), big=('first_difference_over_1e6_year', 'first'), abs=('max_abs_trillion_yen', 'max'), rel=('max_relative', 'max')).to_string())
