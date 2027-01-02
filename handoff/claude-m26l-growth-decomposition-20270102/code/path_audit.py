#!/usr/bin/env python3
"""path_audit.py <prior> <out>: demand -> expectation -> target -> order -> finance -> delivery -> capital, from the saved originals."""
import csv
import math
import sys
from pathlib import Path

csv.field_size_limit(10**9)
PRIOR, OUT = Path(sys.argv[1]), Path(sys.argv[2])
CASES = ['%s_%s_%s' % (a, b, c) for a in ('DF', 'DFC') for b in ('M05', 'ZERO') for c in ('SQ', 'F', 'N3')]
YEARS = range(2027, 2056)


def read(g, c, n):
    return {int(r['year']): r for r in csv.DictReader(open(PRIOR / g / c / (n + '.csv')))}


def f(r, n):
    return float(r.get(n) or 0)


def div(a, b):
    return a / b if b else ''


annual, summary = [], []
for g in ('r', 'p'):
    for c in CASES:
        K, I, Cr = read(g, c, 'Kernel_ON_Annual'), read(g, c, 'Investment_Price_Annual'), read(g, c, 'Credit_Annual')
        rows = []
        for y in YEARS:
            k, i = K[y], I[y]
            kp = sum(f(k, 'm25e_%s_open' % a) for a in 'BNG')
            want = f(i, 'firm_real_wanted_replacement') + f(i, 'firm_real_wanted_expansion')
            cap = f(k, 'capacity')
            rows.append(dict(
                generation=g, case=c, year=y,
                demand_desired_over_capacity=div(f(k, 'research_desired_volume'), cap),
                demand_realised_over_capacity=div(f(k, 'research_realized_volume'), cap),
                expected_demand_over_capacity=div(f(k, 'M25C_expected_demand'), cap),
                lagged_operating_return=k.get('research_lagged_return', ''),
                return_factor=k.get('research_return_factor', ''),
                spare_output=k.get('research_spare_output', ''),
                demand_pressure=k.get('research_demand_pressure', ''),
                supply_side_target_over_capital=div(f(k, 'STRUCT_k_supply'), kp),
                demand_side_target_over_capital=div(f(k, 'STRUCT_k_demand'), kp),
                target_over_capital=div(f(k, 'M25C_target'), f(k, 'M25C_capital_for_gap')),
                business_dep_real=f(k, 'm25e_B_dep'),
                wanted_replacement_real=f(i, 'firm_real_wanted_replacement'),
                wanted_expansion_real=f(i, 'firm_real_wanted_expansion'),
                financed_real=f(i, 'firm_real_financed'),
                delivered_real=f(i, 'firm_real_formation'),
                financed_over_wanted=div(f(i, 'firm_real_financed'), want),
                delivered_over_financed=div(f(i, 'firm_real_formation'), f(i, 'firm_real_financed')),
                delivered_over_dep=div(f(k, 'm25e_B_invest'), f(k, 'm25e_B_dep')),
                ordinary_unfilled_carried=f(k, 'M26D_backlog_carried'),
                supply_ration_scale=f(k, 'RAT_scale'),
                unrealised_firm_investment=f(k, 'RAT_unrealised_I_firm'),
                credit_demand_nfc=f(Cr[y], 'demand_nfc'),
                business_investment_self_funds=k.get('CFP_investment_self_funds', ''),
                funds_offered=f(i, 'firm_funds_nfc'),
                capital_over_capacity=div(kp, cap)))
        annual += rows
        for name, lo, hi in (('2027-2035', 2027, 2035), ('2036-2045', 2036, 2045), ('2046-2055', 2046, 2055)):
            sub = [r for r in rows if lo <= r['year'] <= hi]
            m = lambda n: math.fsum(float(r[n] or 0) for r in sub) / len(sub)
            summary.append(dict(generation=g, case=c, period=name, years=len(sub),
                years_desired_above_capacity=sum(float(r['demand_desired_over_capacity']) > 1 + 1e-9 for r in sub),
                years_expected_above_95pct=sum(float(r['expected_demand_over_capacity'] or 0) > .95 for r in sub),
                years_target_above_capital=sum(float(r['target_over_capital'] or 0) > 1 for r in sub),
                years_wanted_expansion=sum(r['wanted_expansion_real'] > 1e-9 for r in sub),
                years_credit_demand=sum(r['credit_demand_nfc'] > 1e-9 for r in sub),
                desired_over_capacity=m('demand_desired_over_capacity'), expected_over_capacity=m('expected_demand_over_capacity'),
                lagged_return=m('lagged_operating_return'), return_factor=m('return_factor'),
                supply_target_over_capital=m('supply_side_target_over_capital'), target_over_capital=m('target_over_capital'),
                wanted_over_dep=math.fsum(r['wanted_replacement_real'] + r['wanted_expansion_real'] for r in sub) / math.fsum(r['business_dep_real'] for r in sub),
                financed_over_wanted=m('financed_over_wanted'), delivered_over_financed=m('delivered_over_financed'),
                delivered_over_dep=m('delivered_over_dep'), supply_ration_scale=m('supply_ration_scale'),
                capital_over_capacity=m('capital_over_capacity')))
for name, data in (('Path_Audit_Annual.csv', annual), ('Path_Audit_Summary.csv', summary)):
    with open(OUT / name, 'w', newline='', encoding='utf-8') as h:
        w = csv.DictWriter(h, fieldnames=list(data[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(data)
n = len(annual)
print('rows', n, 'desired>capacity', sum(float(r['demand_desired_over_capacity']) > 1 + 1e-9 for r in annual),
      'target>capital', sum(float(r['target_over_capital'] or 0) > 1 for r in annual),
      'wanted expansion', sum(r['wanted_expansion_real'] > 1e-9 for r in annual),
      'credit demand', sum(r['credit_demand_nfc'] > 1e-9 for r in annual),
      'fin<want', sum(float(r['financed_over_wanted'] or 1) < 1 - 1e-9 for r in annual),
      'deliv<fin', sum(float(r['delivered_over_financed'] or 1) < 1 - 1e-9 for r in annual))
for r in summary:
    if r['case'] in ('DF_M05_SQ', 'DF_M05_F', 'DF_M05_N3', 'DF_ZERO_N3') and r['generation'] in 'rp':
        print(r['generation'], r['case'], r['period'], 'des %.3f exp %.3f ret %.2f tgt %.3f ksup %.3f wd %.3f fw %.3f df %.3f dd %.3f K/Y %.2f' % tuple(
            r[x] for x in ('desired_over_capacity', 'expected_over_capacity', 'return_factor', 'target_over_capital', 'supply_target_over_capital', 'wanted_over_dep', 'financed_over_wanted', 'delivered_over_financed', 'delivered_over_dep', 'capital_over_capacity')),
            'yrs_t>K', r['years_target_above_capital'])
