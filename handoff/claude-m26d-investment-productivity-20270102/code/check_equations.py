#!/usr/bin/env python3
"""check_equations.py <out.csv> <run dir:rho,lambda,ecm,theta,effect,rho0,phimax,delta,pay>...

Recomputes the M-26d research equations from each run's own outputs (a switch that is unset is given as -1)."""
import csv
import math
import sys
from pathlib import Path

csv.field_size_limit(10**9)


def f(r, k):
    v = r.get(k, '')
    return float(v) if v not in ('', None) else 0.0


def check(d, rho, lam, psi, theta, effect, rho0, phimax, delta, pay):
    k = {int(r['year']): r for r in csv.DictReader(open(d / 'Kernel_ON_Annual.csv'))}
    inv = {int(r['year']): r for r in csv.DictReader(open(d / 'Investment_Price_Annual.csv'))}
    err = dict(unfilled_not_capitalised=0.0, backlog=0.0, shortage=0.0, wage=0.0, ls_stock=0.0, ls_book=0.0,
               ls_target=0.0, ls_order=0.0, production=0.0)
    unmet = {y: max(0.0, f(r, 'desired_volume') - f(r, 'real_volume')) for y, r in k.items() if y > 2026}
    unmet[2025] = unmet[2026] = 0.0
    s0 = f(k[2027], 'm25e_rent_share')
    alpha, beta = (0.35 - s0) / (1 - s0), 0.65 / (1 - s0)
    kp0 = sum(f(k[2027], 'm25e_%s_open' % a) for a in 'BNG')
    wage_prev = 0.0

    def up(name, value):
        err[name] = max(err[name], abs(value))

    for y in range(2027, 2056):
        r = k[y]
        up('unfilled_not_capitalised',
           max(0.0, f(inv[y], 'firm_real_formation') - f(inv[y], 'firm_real_financed')))
        u = f(r, 'M26D_shortage')
        want_u = min(0.3, min(unmet[y - 1], unmet[y - 2]) / f(k[y - 1], 'capacity'))
        if r.get('M26D_shortage', '') != '':
            up('shortage', want_u - u)
        if rho >= 0:
            up('backlog', f(r, 'M26D_backlog_carried') - rho * f(r, 'M26D_unfilled_ordinary'))
            up('backlog', f(r, 'M26D_cancelled') + f(r, 'M26D_backlog_carried') - f(r, 'M26D_unfilled_ordinary'))
            if y > 2027:
                up('backlog', f(r, 'M26D_backlog_open') - f(k[y - 1], 'M26D_backlog_carried'))
        if lam >= 0:
            want = (1 - psi) * wage_prev + lam * u * (f(r, 'M26D_ability_to_pay') if pay else 1.0)
            up('wage', want - f(r, 'M26D_wage_premium'))
            wage_prev = f(r, 'M26D_wage_premium')
        if theta >= 0:
            book_rate = f(r, 'm25e_B_dep') / f(r, 'm25e_B_open')
            if y < 2055:
                up('ls_stock', f(k[y + 1], 'M26D_ls_stock') -
                   (f(r, 'M26D_ls_stock') * (1 - delta) + f(r, 'M26D_ls_delivered')))
                if effect:
                    up('ls_book', f(k[y + 1], 'M26D_ls_book') -
                       (f(r, 'M26D_ls_book') * (1 - book_rate) + f(r, 'M26D_ls_delivered')))
            profitable = phimax * max(0.0, 1.0 - (delta + 0.02) / (rho0 * f(r, 'M26D_relative_wage')))
            gap = (1.0 + u) ** ((1.0 - s0) / 0.65) - 1.0
            target_phi = min(theta * gap, profitable)
            stock = -(phimax * 0.65 * f(k[y - 1], 'real_gdp') / rho0) * math.log(1.0 - target_phi / phimax)
            up('ls_target', stock - f(r, 'M26D_ls_target'))
            up('ls_order', max(0.0, delta * f(r, 'M26D_ls_stock') + 0.3 * (stock - f(r, 'M26D_ls_stock')))
               - f(r, 'M26D_ls_order'))
        # production function with the augmentation and without the labour-saving book stock
        opening = {a: f(r, 'm25e_%s_open' % a) - f(r, 'm25e_%s_damage' % a) for a in 'BNG'}
        kp = sum(opening.values())
        book = f(r, 'M26D_ls_book') if (theta >= 0 and effect) else 0.0
        phi = f(r, 'M26D_augmentation') if (theta >= 0 and effect) else 0.0
        market = ((1 - s0) * f(r, 'b10_technology') ** (1 / (1 - s0)) * f(r, 'b10_labor_index') ** beta
                  * (kp / kp0) ** alpha * (1 + phi) ** beta * ((kp - book) / kp) ** alpha)
        want = 580.0 * f(r, 'capacity_disruption') * market
        up('production', want - f(r, 'b10_m25e_capacity_market'))
    return err


rows = []
for arg in sys.argv[2:]:
    path, flags = arg.rsplit(':', 1)
    values = [float(x) for x in flags.split(',')]
    d = Path(path)
    rows.append(dict(run=d.name, **check(d, *values)))
with open(sys.argv[1], 'w', newline='') as h:
    w = csv.DictWriter(h, fieldnames=list(rows[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
print(len(rows), {k: max(r[k] for r in rows) for k in rows[0] if k != 'run'})
