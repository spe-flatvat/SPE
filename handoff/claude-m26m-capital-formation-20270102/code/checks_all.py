#!/usr/bin/env python3
"""checks_all.py <runs> <out> <job files...>: strict GDP / delivery / accounting / capital / time-order checks (M-26g
function read unchanged), price equation, supply ceiling and switch/scope consistency for every X_* run."""
import csv
import math
import sys
from pathlib import Path

csv.field_size_limit(10**9)
runs, out = Path(sys.argv[1]), Path(sys.argv[2])
here = Path(__file__).resolve().parent
GS = (here / 'm26g_compare.py').read_text()
exec(GS[GS.index('def read(d, name):'):GS.index('def series(d):')])
exec(GS[GS.index('def check(d, tag):'):GS.index('SETTINGS = {}')])
PI = (here / 'price_identity.py').read_text()
exec(PI[PI.index('def clip(x, lo, hi):'):PI.index('def main') if 'def main' in PI else PI.index('    out, rows = Path(sys.argv[1]), []') ])
SETTINGS = {}
for path in sys.argv[3:]:
    for line in open(path):
        if line.strip():
            tag, _, *kv = line.split()
            SETTINGS[tag] = dict(x.split('=', 1) for x in kv)
rows = []
for d in sorted(runs.glob('X_*')):
    tag = d.name[2:]
    r = check(d, tag)
    k = by_year(d, 'Kernel_ON_Annual')
    env = SETTINGS[tag]
    r['max_gdp_over_capacity'] = max(f(k[y], 'b10_output') / f(k[y], 'capacity') - 1 for y in range(2027, 2056))
    r['supply_ceiling_check'] = 'PASS' if r['max_gdp_over_capacity'] <= 1e-9 else 'FAIL'
    worst, _ = residual(d, float(env['SPE_STRUCT_PRICE']), float(env['SPE_M26H_SLACK']) if env.get('SPE_M26H_SLACK') else None)
    r['price_equation_max_residual'] = worst
    r['price_equation_check'] = 'PASS' if worst <= 1e-9 else 'FAIL'
    private = env.get('SPE_M26M_SCOPE') == 'PRIVATE'
    err = 0.0
    if private:
        # the private target ratio at the 2027 opening must be B0 over market output, and G must stay outside the gap
        for y in range(2027, 2056):
            gap = f(k[y], 'M26M_gap_capital')
            err = max(err, gap - (f(k[y], 'm25e_B_open') + f(k[y], 'M25C_recovery_backlog') + 1e-6))
        err = max(err, abs(f(k[2027], 'M26M_ratio') - f(k[2027], 'm25e_B_open') /
                           ((1 - f(k[2027], 'm25e_rent_share')) * 580.0)) if env.get('SPE_M26M_UCSIGMA') is None else 0.0)
    r['private_scope_max_excess'] = err
    rows.append(r)
with open(out, 'w', newline='') as h:
    w = csv.DictWriter(h, fieldnames=list(rows[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
print('runs', len(rows))
for key in ('strict_expenditure_check', 'delivery_basis_check', 'flow_capital_time_checks', 'supply_ceiling_check',
            'price_equation_check'):
    bad = [r['run'] for r in rows if r[key] != 'PASS']
    print(key, len(rows) - len(bad), '/', len(rows), bad[:5])
print('private_scope_max_excess', max(r['private_scope_max_excess'] for r in rows))
