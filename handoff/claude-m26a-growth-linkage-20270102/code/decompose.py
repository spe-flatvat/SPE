#!/usr/bin/env python3
"""decompose.py <runs dir with X_<case>/Kernel_ON_Annual.csv> <out.csv> [case...]

Case x year decomposition of why business capacity-expansion investment is zero or positive, recomputed from the
accepted annual records only (no model run).  Every identity is checked against the engine's own target."""
import csv
import math
import sys
from pathlib import Path

csv.field_size_limit(10**9)
ALPHA = 0.35
BASE = 580.0
CASES = ['%s_%s_%s' % (a, b, c) for a in ('DF', 'DFC') for b in ('M05', 'ZERO') for c in ('SQ', 'F', 'N3')]


def f(r, k):
    v = r.get(k, '')
    return float(v) if v not in ('', None) else float('nan')


def rows(run):
    return {int(r['year']): r for r in csv.DictReader(open(run / 'Kernel_ON_Annual.csv'))}


def main():
    runs, out, cases = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:] or CASES
    result = []
    for case in cases:
        d = rows(runs / ('X_' + case))
        plan = {int(r['year']): r for r in csv.DictReader(open(runs / ('X_' + case) / 'Corporate_Funding_Plan.csv'))}
        first = d[2027]
        kp0 = sum(f(first, 'm25e_%s_open' % a) for a in 'BNG')
        s0 = None
        for y in sorted(d):
            if y < 2027:
                continue
            r = d[y]
            kp = sum(f(r, 'm25e_%s_open' % a) for a in 'BNG')
            s = f(r, 'm25e_rent_share')
            k_gap, ks, kd, v = (f(r, k) for k in ('M25C_capital_for_gap', 'STRUCT_k_supply', 'STRUCT_k_demand', 'STRUCT_ratio'))
            target, cap_t, yexp = (f(r, k) for k in ('M25C_target', 'M25C_target_capacity', 'M25C_expected_demand'))
            # the opening ratio v0 = KP0 / ((1-s0)*580); s0 follows from the first year's rent share
            if s0 is None:
                s0 = s  # the production function and v0 keep the opening rent share (2027 = opening)
            v0 = kp0 / ((1 - s0) * BASE)
            log_gap = math.log(v * cap_t / kp)
            alpha_m = (ALPHA - s0) / (1 - s0)
            ks_check = kp * math.exp(log_gap / (1 - ALPHA))
            ks_consistent = kp * math.exp(log_gap / (1 - alpha_m))
            price = math.log(v / v0)
            labour = (1 - ALPHA) / (1 - s0) * math.log(f(r, 'capacity_labor_index'))
            technology = math.log(f(r, 'capacity_technology')) / (1 - s0)
            capital = -(1 - alpha_m) * math.log(kp / kp0)
            residual = log_gap - (price + labour + technology + capital)
            increment = target - min(ks, kd)
            p = plan[y]
            demand_wanted = float(p['maintenance_demand']) + float(p['expansion_demand'])
            result.append(dict(
                case=case, year=y, capital_for_gap=k_gap, k_supply=ks, k_demand=kd, binding='SUPPLY' if ks <= kd else 'DEMAND',
                unmet_demand_increment=increment, target=target, target_over_capital=target / k_gap - 1,
                supply_target_over_capital=ks / k_gap - 1, demand_target_over_capital=kd / k_gap - 1,
                expansion_wanted=f(r, 'F_exp_wanted'), increment_needed=max(0.0, k_gap - min(ks, kd)),
                ratio_v=v, ln_price=price, ln_labour=labour, ln_technology=technology, ln_capital_stock=capital, identity_residual=residual, ks_identity_residual=ks_check - ks,
                k_supply_consistent_exponent=ks_consistent, capital_productivity_market=alpha_m * cap_t / kp,
                expected_demand=yexp, capacity_for_target=cap_t, expected_over_capacity=yexp / cap_t,
                desired_over_capacity=f(r, 'desired_volume') / f(r, 'capacity'), utilisation=f(r, 'real_volume') / f(r, 'capacity'),
                self_funds=float(p['investment_self_funds']), investment_wanted_nominal=demand_wanted,
                self_funds_over_wanted=float(p['investment_self_funds']) / demand_wanted,
                credit_request=float(p['credit_request']), delivery_ratio=f(r, 'F_delivery_ratio'),
                replacement_wanted=f(r, 'F_repl_wanted'), delivered=f(r, 'F_delivered'),
                productive_capital_change=sum(f(r, 'm25e_%s_close' % a) - f(r, 'm25e_%s_open' % a) for a in 'BNG'),
                rationed_firm_investment_real=f(r, 'RAT_unrealised_I_firm') / f(r, 'defl'),
                productive_investment=sum(f(r, 'm25e_%s_invest' % a) for a in 'BNG'),
                productive_depreciation=sum(f(r, 'm25e_%s_dep' % a) for a in 'BNG'),
                productive_damage=sum(f(r, 'm25e_%s_damage' % a) for a in 'BNG'),
                productive_repair=sum(f(r, 'm25e_%s_repair' % a) for a in 'BNG')))
    with open(out, 'w', newline='') as h:
        w = csv.DictWriter(h, fieldnames=list(result[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(result)
    n = len(result)
    print('rows', n, 'max identity residual', max(abs(x['identity_residual']) for x in result),
          'max Ks residual', max(abs(x['ks_identity_residual']) for x in result))
    print('expansion > 0:', sum(x['expansion_wanted'] > 1e-9 for x in result), ' target>capital:', sum(x['target'] > x['capital_for_gap'] for x in result),
          ' supply binding:', sum(x['binding'] == 'SUPPLY' for x in result), ' credit>0:', sum(x['credit_request'] > 1e-9 for x in result),
          ' desired>capacity:', sum(x['desired_over_capacity'] > 1 + 1e-9 for x in result), ' rationed investment:', sum(x['delivery_ratio'] < 1 - 1e-9 for x in result))
    print('min self funds / wanted', min(x['self_funds_over_wanted'] for x in result))
    print('supply target > capital:', sum(x['k_supply'] > x['capital_for_gap'] for x in result),
          ' demand target > capital:', sum(x['k_demand'] > x['capital_for_gap'] for x in result))


main()
