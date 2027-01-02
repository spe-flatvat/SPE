#!/usr/bin/env python3
"""check_equations.py <out.csv> <run dir>...: recompute the research equations from each run's own outputs."""
import csv
import math
import sys
from pathlib import Path

csv.field_size_limit(10**9)


def f(r, k):
    v = r.get(k, '')
    return float(v) if v not in ('', None) else 0.0


def check(d, kappa):
    k = {int(r['year']): r for r in csv.DictReader(open(d / 'Kernel_ON_Annual.csv'))}
    err = dict(lasting=0.0, premium=0.0, supply_target=0.0, growth=0.0, expansion_identity=0.0)
    unmet = {y: max(0.0, f(r, 'desired_volume') - f(r, 'real_volume')) for y, r in k.items() if y > 2026}
    unmet[2025] = unmet[2026] = 0.0
    ge_prev, yr_prev = 0.0, None
    for y in range(2027, 2056):
        r = k[y]
        s = f(k[2027], 'm25e_rent_share')     # the opening observed share (the multiplier is 1 in 2027)
        capital = sum(f(r, 'm25e_%s_open' % a) for a in 'BNG')
        traced = r.get('M26C_lasting_unmet', '') != ''
        mu = f(r, 'M26C_premium')
        if traced:
            lasting = min(unmet[y - 1], unmet[y - 2])
            err['lasting'] = max(err['lasting'], abs(lasting - f(r, 'M26C_lasting_unmet')))
            if kappa:
                want = kappa * math.log1p(min(0.3, f(r, 'M26C_lasting_unmet') / f(k[y - 1], 'capacity')))
                err['premium'] = max(err['premium'], abs(want - mu))
        ratio = f(r, 'STRUCT_ratio') * (1.0 + mu)
        cap = f(r, 'M25C_target_capacity')
        alpha = (0.35 - s) / (1 - s) if ALPHA else 0.35
        want = capital * (ratio * cap / capital) ** (1.0 / (1.0 - alpha))
        err['supply_target'] = max(err['supply_target'], abs(want - f(r, 'STRUCT_k_supply')))
        if EXPECT:
            ge = f(r, 'M26C_expected_growth')
            yr = f(r, 'F_Yexp_real') / (1.0 + ge)
            if yr_prev is not None:
                want = 0.5 * (yr / yr_prev - 1.0) + 0.5 * ge_prev
                err['growth'] = max(err['growth'], abs(want - ge))
            ge_prev, yr_prev = ge, yr
    return err


rows = []
for arg in sys.argv[2:]:
    path, flags = arg.split(':')
    kappa_, EXPECT, ALPHA = (float(x) for x in flags.split(','))
    d = Path(path)
    rows.append(dict(run=d.name, kappa=kappa_, expect=int(EXPECT), alpha=int(ALPHA), **check(d, kappa_)))
with open(sys.argv[1], 'w', newline='') as h:
    w = csv.DictWriter(h, fieldnames=list(rows[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
print(len(rows), {k: max(r[k] for r in rows) for k in ('lasting', 'premium', 'supply_target', 'growth')})
