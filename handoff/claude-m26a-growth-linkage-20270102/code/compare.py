#!/usr/bin/env python3
"""compare.py <runs dir> <fixed dir> <out dir>  -- base vs TARGET_ALPHA, and F / N3 against the status quo.

Volumes are the engine's constant-price volumes (Volume_Measure_Annual) for GDP and market consumption; other
"real" columns are nominal values divided by the GDP deflator and are labelled *_deflated."""
import csv
import sys
from pathlib import Path

csv.field_size_limit(10**9)
runs, fixed, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
CASES = ['%s_%s_%s' % (a, b, c) for a in ('DF', 'DFC') for b in ('M05', 'ZERO') for c in ('SQ', 'F', 'N3')]


def load(d, name):
    return {int(r['year']): r for r in csv.DictReader(open(d / (name + '.csv')))}


def f(r, k):
    v = r.get(k, '')
    return float(v) if v not in ('', None) else 0.0


FLOW = ['real_gdp', 'nominal_gdp', 'market_consumption', 'household_disposable_deflated', 'wage_bill_deflated',
        'operating_surplus_deflated', 'firm_investment_real', 'rationed_firm_investment_real', 'government_investment_real',
        'government_tax', 'government_primary_expenditure', 'government_interest_paid', 'government_primary_balance',
        'rebate_cash_paid', 'unidentified_government_outlay', 'desired_volume',
        'replacement_wanted_deflated', 'expansion_wanted_deflated', 'firm_investment_delivered_deflated',
        'recovery_repair_real', 'credit_request_nfc', 'credit_approved_nfc', 'credit_executed_nfc', 'credit_repaid_nfc']
STOCK = ['real_gdp', 'capacity', 'government_debt', 'productive_capital', 'nfc_loans', 'nfc_deposits', 'unidentified_deposits',
         'price_level', 'utilisation',
         'technology', 'labour', 'output_per_worker']
AT2055 = ['nominal_gdp', 'market_consumption', 'household_disposable_deflated', 'wage_bill_deflated',
          'operating_surplus_deflated', 'firm_investment_real']


def series(d):
    k, v, c = load(d, 'Kernel_ON_Annual'), load(d, 'Volume_Measure_Annual'), load(d, 'Credit_Annual')
    fis = {int(r['year']): r for r in csv.DictReader(open(d / 'Kernel_ON_Fiscal.csv')) if r['scope'] == 'GENERAL_GOVERNMENT'}
    reb = load(d, 'F_Rebate_Annual') if (d / 'F_Rebate_Annual.csv').exists() else {}
    res = {}
    for y in range(2027, 2056):
        r, g, p = k[y], fis[y], f(k[y], 'defl')
        res[y] = dict(
            real_gdp=f(v[y], 'real_gdp_constant_price'), nominal_gdp=f(r, 'gdp_nominal'),
            market_consumption=f(v[y], 'market_volume_constant_price'), household_disposable_deflated=f(r, 'HH_disposable') / p,
            wage_bill_deflated=f(r, 'wage_bill') / p, operating_surplus_deflated=(f(r, 'os_nfc') + f(r, 'os_fin')) / p,
            firm_investment_real=f(r, 'capital_firm_real'), rationed_firm_investment_real=f(r, 'RAT_unrealised_I_firm') / p,
            government_investment_real=f(r, 'capital_government_real'), government_tax=f(g, 'tax'),
            government_primary_expenditure=f(g, 'primary_expenditure'), government_interest_paid=f(g, 'interest_paid'),
            government_primary_balance=f(g, 'pb'), rebate_cash_paid=f(reb.get(y, {}), 'rebate_cash_paid'),
            unidentified_government_outlay=f(r, 'G_unid_outlay'), credit_executed_nfc=f(c[y], 'executed_nfc'),
            replacement_wanted_deflated=f(r, 'F_repl_wanted') / p, expansion_wanted_deflated=f(r, 'F_exp_wanted') / p,
            firm_investment_delivered_deflated=f(r, 'F_delivered') / p,
            recovery_repair_real=sum(f(r, 'm25e_%s_repair' % a) for a in 'BNG'),
            credit_request_nfc=f(c[y], 'demand_nfc'), credit_approved_nfc=f(c[y], 'approved_nfc'),
            credit_repaid_nfc=f(r, 'credit_paid_nfc'), technology=f(r, 'capacity_technology'), labour=f(r, 'labor'),
            output_per_worker=f(v[y], 'real_gdp_constant_price') / f(r, 'labor'),
            desired_volume=f(r, 'desired_volume'), capacity=f(r, 'capacity'), government_debt=f(g, 'debt_close'),
            productive_capital=sum(f(r, 'm25e_%s_close' % a) for a in 'BNG'), nfc_loans=f(r, 'LOAN_L_NFC'),
            nfc_deposits=f(r, 'DEP_NFC'), unidentified_deposits=f(r, 'DEP_UNID'), price_level=p,
            utilisation=f(r, 'real_volume') / f(r, 'capacity'),
            slack=int(f(r, 'real_volume') < f(r, 'capacity') - 1e-6))
    return res


def row(s):
    d = {k + '_sum': sum(s[y][k] for y in s) for k in FLOW}
    d.update({k + '_2055': s[2055][k] for k in STOCK + AT2055})
    d['demand_constrained_years'] = sum(s[y]['slack'] for y in s)
    return d


def write(name, data):
    with open(out / name, 'w', newline='') as h:
        w = csv.DictWriter(h, fieldnames=list(data[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(data)


def main():
    base = {c: series(fixed / ('X_' + c)) for c in CASES}
    alpha = {c: series(runs / ('X_AL_' + c)) for c in CASES}
    levels, diffs, policy, annual = [], [], [], []
    for c in CASES:
        b, a = row(base[c]), row(alpha[c])
        levels.append(dict(case=c, variant='BASE', **b))
        levels.append(dict(case=c, variant='TARGET_ALPHA', **a))
        diffs.append(dict(case=c, **{k: a[k] - b[k] for k in b}))
    for c in CASES:
        g, p = c.rsplit('_', 1)
        if p == 'SQ':
            continue
        for var, s in (('BASE', base), ('TARGET_ALPHA', alpha)):
            x, y = row(s[c]), row(s[g + '_SQ'])
            policy.append(dict(environment=g, policy=p, variant=var, **{k: x[k] - y[k] for k in x}))
        for year in range(2027, 2056):
            annual.append(dict(environment=g, policy=p, year=year,
                               **{k: base[c][year][k] - base[g + '_SQ'][year][k] for k in base[c][year]}))
    write('Levels.csv', levels)
    write('TargetAlpha_minus_Base.csv', diffs)
    write('Policy_minus_SQ.csv', policy)
    write('Policy_minus_SQ_Annual.csv', annual)
    print(len(levels), len(diffs), len(policy), len(annual))


main()
