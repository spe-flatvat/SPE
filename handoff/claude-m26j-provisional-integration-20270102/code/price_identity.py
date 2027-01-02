#!/usr/bin/env python3
"""price_identity.py <out.csv> <label=run folder>...: recompute the research price equation from saved annual values.

log inflation(t) = 0.5 ln 1.02 + 0.25 log inflation(t-1) + kappa min(0.3, max(0, gap(t-1))) + idle(t-1)
                   + 0.15 clip(unit cost growth(t-1)) - 0.05 clip(productivity growth(t-1))       (2029-2055)
gap = (desired - capacity) / output.  idle = -0.03 min(0.2, 1-u), or -slack min(0.2, 1-u) with SPE_M26H_SLACK.
kappa, slack and the wage-expectation switch are read from the run settings passed as label=folder|kappa|slack|wageexp.
Wage reset: ((contract / price))^0.5 with contract = previous price x 1.02, or x previous inflation (WAGEEXP)."""
import csv
import math
import sys
from pathlib import Path

csv.field_size_limit(10**9)


def clip(x, lo, hi):
    return max(lo, min(hi, x))


def residual(folder, kappa, slack, shock_years=()):
    k = {int(r['year']): r for r in csv.DictReader(open(Path(folder) / 'Kernel_ON_Annual.csv'))}
    g = lambda y, n: float(k[y][n])
    infl = lambda y: math.log(g(y, 'defl') / g(y - 1, 'defl'))
    cost = lambda y: g(y, 'comp_total') / (g(y, 'defl') * g(y, 'b10_output'))
    prod = lambda y: g(y, 'b10_output') / g(y, 'labor')
    worst, year_of = 0.0, None
    for y in range(2029, 2056):
        p = y - 1
        gap = (g(p, 'b10_desired') - g(p, 'capacity')) / g(p, 'b10_output')
        under = min(.2, max(0.0, 1 - min(1.0, g(p, 'b10_output') / g(p, 'capacity'))))
        want = (.5 * math.log(1.02) + .25 * infl(p) + kappa * min(.3, max(0.0, gap))
                - (.03 if slack is None else slack) * under
                + .15 * clip(math.log(cost(p) / cost(p - 1)), -.08, .08)
                - .05 * clip(math.log(prod(p) / prod(p - 1)), -.08, .08))
        r = abs(infl(y) - want)
        if y not in shock_years and r > worst:
            worst, year_of = r, y
    return worst, year_of


def main():
    out, rows = Path(sys.argv[1]), []
    for item in sys.argv[2:]:
        label, spec = item.split('=', 1)
        folder, kappa, slack = spec.split('|')
        worst, year = residual(folder, float(kappa), float(slack) if slack else None)
        rows.append(dict(run=label, kappa=kappa, slack=slack or '-0.03 base', max_abs_residual=worst, worst_year=year or '',
                         result='PASS' if worst <= 1e-9 else 'DIFFERS'))
    with open(out, 'w', newline='') as h:
        w = csv.DictWriter(h, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    print('runs', len(rows), 'pass', sum(r['result'] == 'PASS' for r in rows))
    for r in rows:
        if r['result'] != 'PASS':
            print(r)


if __name__ == '__main__':
    main()
