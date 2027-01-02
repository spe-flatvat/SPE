"""compare.py <runs dir> <fixed dir> <out dir> -- linked runs (M-26b switch) against the fixed controls.

Volumes are the engine's constant-price volumes (Volume_Measure_Annual) for GDP and market consumption.
Columns ending _deflated are nominal values divided by the GDP deflator; everything else is nominal trillion yen."""
import csv
import math
import sys
from pathlib import Path

csv.field_size_limit(10**9)
runs, fixed, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
CASES = ['%s_%s_%s' % (a, b, c) for a in ('DF', 'DFC') for b in ('M05', 'ZERO') for c in ('SQ', 'F', 'N3')]
VARIANTS = dict(LK='SAIDX+CAPXFER+LAND', S1='SAIDX', S2='CAPXFER', S3='LAND', D1='LINK+EMPREL', D2='LINK(capital to NFC)')


def load(d, name):
    return {int(r['year']): r for r in csv.DictReader(open(d / (name + '.csv')))}


def f(r, k):
    v = r.get(k, '')
    return float(v) if v not in ('', None) else 0.0


def series(d):
    k, v, c = load(d, 'Kernel_ON_Annual'), load(d, 'Volume_Measure_Annual'), load(d, 'Credit_Annual')
    fis = {int(r['year']): r for r in csv.DictReader(open(d / 'Kernel_ON_Fiscal.csv'))
           if r['scope'] == 'GENERAL_GOVERNMENT'}
    legs = {}
    for r in csv.DictReader(open(d / 'ledger.csv')):
        if r['payer'] == 'GOV' and r['year'] != '2026':
            i = r['item']
            key = ('to_unid' if i == 'gov_other_outlay_not_purchase_unidentified_payee' else
                   'to_hh_social_assistance' if i == 'gov_social_assistance_cash_identified' else
                   'to_capital_transfer' if i.startswith(('m26b_capital_transfer', 'm26b_capacct_transfer')) else
                   'to_land_sellers' if i.startswith('m26b_capacct_land') else
                   'to_hh_employment_related' if i == 'm26b_employment_related_benefit_cash' else None)
            if key:
                y = int(r['year'])
                legs[y, key] = legs.get((y, key), 0.) + float(r['accrued'])
    res = {}
    for y in range(2027, 2056):
        r, g, p, vv, cr = k[y], fis[y], f(k[y], 'defl'), v[y], c[y]
        res[y] = dict(
            desired_volume=f(r, 'desired_volume'), real_gdp=f(vv, 'real_gdp_constant_price'),
            nominal_gdp=f(r, 'gdp_nominal'), capacity=f(r, 'capacity'), price_level=p,
            unmet_orders_nominal=f(vv, 'unmet_nominal'), unpaid_household_orders=f(vv, 'unpaid_household_orders'),
            household_disposable_deflated=f(r, 'HH_disposable') / p, household_income_used_deflated=f(r, 'HH_Yd') / p,
            market_consumption=f(vv, 'market_volume_constant_price'), household_deposits=f(r, 'DEP_HH'),
            operating_surplus_deflated=(f(r, 'os_nfc') + f(r, 'os_fin')) / p, nfc_deposits=f(r, 'DEP_NFC'),
            replacement_wanted_deflated=f(r, 'F_repl_wanted') / p, expansion_wanted_deflated=f(r, 'F_exp_wanted') / p,
            replacement_financed_deflated=f(r, 'F_fin_repl') / p, expansion_financed_deflated=f(r, 'F_fin_exp') / p,
            firm_investment_delivered_deflated=f(r, 'F_delivered') / p, firm_investment_real=f(r, 'capital_firm_real'),
            productive_capital=sum(f(r, 'm25e_%s_close' % a) for a in 'BNG'),
            credit_request_nfc=f(cr, 'demand_nfc'), credit_approved_nfc=f(cr, 'approved_nfc'),
            credit_executed_nfc=f(cr, 'executed_nfc'), credit_request_hh=f(cr, 'demand_hh'),
            credit_approved_hh=f(cr, 'approved_hh'), credit_executed_hh=f(cr, 'executed_hh'),
            nfc_loans=f(r, 'LOAN_L_NFC'), government_tax=f(g, 'tax'),
            government_primary_expenditure=f(g, 'primary_expenditure'), government_interest_paid=f(g, 'interest_paid'),
            government_primary_balance=f(g, 'pb'), government_debt=f(g, 'debt_close'),
            government_deposits=f(r, 'DEP_GOV'), government_unpaid=f(r, 'AP_GOV'),
            exports_nominal=f(r, 'X'), imports_nominal=f(r, 'M'), net_exports_nominal=f(r, 'X') - f(r, 'M'),
            rest_of_world_deposits=f(r, 'DEP_ROW'), unid_deposits=f(r, 'DEP_UNID'),
            unid_outlay_formed=f(r, 'G_unid_outlay'),
            **{n: legs.get((y, n), 0.) for n in ('to_unid', 'to_hh_social_assistance', 'to_capital_transfer',
                                                 'to_land_sellers', 'to_hh_employment_related')},
            demand_constrained=int(f(r, 'real_volume') < f(r, 'capacity') - 1e-6))
    return res


STOCK = ('price_level', 'capacity', 'household_deposits', 'nfc_deposits', 'productive_capital', 'nfc_loans',
         'government_debt', 'government_deposits', 'government_unpaid', 'rest_of_world_deposits', 'unid_deposits')
RATE = ('demand_constrained',)


def row(s):
    d = {}
    for name in s[2027]:
        if name in STOCK:
            d[name + '_2055'] = s[2055][name]
        elif name in RATE:
            d[name + '_years'] = sum(s[y][name] for y in s)
        else:
            d[name + '_sum'] = math.fsum(s[y][name] for y in s)
            d[name + '_2055'] = s[2055][name]
    return d


def write(name, data):
    with open(out / name, 'w', newline='') as h:
        w = csv.DictWriter(h, fieldnames=list(data[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(data)


def main():
    base = {c: series(fixed / ('X_' + c)) for c in CASES}
    var = {}
    for prefix in VARIANTS:
        for c in CASES:
            d = runs / ('X_%s_%s' % (prefix, c))
            if d.exists():
                var[prefix, c] = series(d)
    levels = [dict(case=c, variant='CONTROL', **row(base[c])) for c in CASES]
    diffs, annual = [], []
    for (prefix, c), s in var.items():
        a, b = row(s), row(base[c])
        levels.append(dict(case=c, variant=VARIANTS[prefix], **a))
        diffs.append(dict(case=c, variant=VARIANTS[prefix], **{k: a[k] - b[k] for k in b}))
    for c in CASES:
        for year in range(2027, 2056):
            annual.append(dict(case=c, variant='CONTROL', year=year, **base[c][year]))
            if ('LK', c) in var:
                annual.append(dict(case=c, variant=VARIANTS['LK'], year=year, **var['LK', c][year]))
    policy = []
    for c in CASES:
        g, p = c.rsplit('_', 1)
        if p == 'SQ':
            continue
        for label, s in (('CONTROL', base), (VARIANTS['LK'], {k[1]: v for k, v in var.items() if k[0] == 'LK'})):
            if c in s and g + '_SQ' in s:
                x, y = row(s[c]), row(s[g + '_SQ'])
                policy.append(dict(environment=g, policy=p, variant=label, **{k: x[k] - y[k] for k in x}))
    write('Levels.csv', levels)
    write('Link_minus_Control.csv', diffs)
    write('Policy_minus_SQ.csv', policy)
    write('Annual.csv', annual)
    print('levels', len(levels), 'diffs', len(diffs), 'policy', len(policy), 'annual', len(annual))


main()
