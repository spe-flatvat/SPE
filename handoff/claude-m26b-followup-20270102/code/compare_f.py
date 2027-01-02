"""compare.py <runs dir> <fixed dir> <m26b dir> <out dir> -- follow-up runs against the fixed controls.

CONTROL = fixed originals; SAIDX = S1_ runs (DF_M05 from M-26b, others new); SAIDX+NETCUR = J_; NETCUR = N1_;
M26B_PROXY = the M-26b three-leg run LK_ (includes proxy splits; reference only).

Volumes are the engine's constant-price volumes (Volume_Measure_Annual) for GDP and market consumption.
Columns ending _deflated are nominal values divided by the GDP deflator; everything else is nominal trillion yen."""
import csv
import math
import sys
from pathlib import Path

csv.field_size_limit(10**9)
runs, fixed, old, out = [Path(a) for a in sys.argv[1:5]]
CASES = ['%s_%s_%s' % (a, b, c) for a in ('DF', 'DFC') for b in ('M05', 'ZERO') for c in ('SQ', 'F', 'N3')]
VARIANTS = dict(S1='SAIDX', J='SAIDX+NETCUR', N1='NETCUR', LK='M26B_PROXY')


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
    flow = {}
    for name in ('ledger', 'repayments'):
        for r in csv.DictReader(open(d / (name + '.csv'))):
            if r['year'] == '2026':
                continue
            y, paid = int(r['year']), float(r['paid'])
            for key, hit in (('unid_received', r['payee'] == 'UNID'), ('unid_paid', r['payer'] == 'UNID'),
                             ('government_receipts_from_unid', r['payer'] == 'UNID' and r['payee'] == 'GOV')):
                if hit:
                    flow[y, key] = flow.get((y, key), 0.) + paid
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
            **{n: flow.get((y, n), 0.) for n in ('unid_received', 'unid_paid', 'government_receipts_from_unid')},
            household_cash_gap_deflated=f(r, 'D_hh_cash_gap') / p,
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
    out.mkdir(exist_ok=True)
    data = {('CONTROL', c): series(fixed / c) for c in CASES}
    for prefix, label in VARIANTS.items():
        for c in CASES:
            name = '%s_%s' % (prefix, c)
            d = next((x for x in (runs / ('X_' + name), old / name) if x.exists()), None)
            if d:
                data[label, c] = series(d)
    levels = [dict(case=c, variant=v, **row(s)) for (v, c), s in data.items()]
    diffs = [dict(case=c, variant=v, **{k: x - row(data['CONTROL', c])[k] for k, x in row(s).items()})
             for (v, c), s in data.items() if v != 'CONTROL']
    neutral = []
    for c in CASES:
        a, b = data['SAIDX+NETCUR', c], data['SAIDX', c]
        pairs = [('SAIDX+NETCUR minus SAIDX', c, a, b)]
        if ('NETCUR', c) in data:
            pairs.append(('NETCUR minus CONTROL', c, data['NETCUR', c], data['CONTROL', c]))
        for label, case, x, y in pairs:
            for name in x[2027]:
                gap = max(abs(x[n][name] - y[n][name]) for n in x)
                neutral.append(dict(comparison=label, case=case, variable=name, max_abs_year_difference=gap))
    annual = [dict(case=c, variant=v, year=y, **s[y]) for (v, c), s in data.items() for y in s if v != 'M26B_PROXY']
    policy = []
    for c in CASES:
        g, p = c.rsplit('_', 1)
        if p == 'SQ':
            continue
        for label in ('CONTROL', 'SAIDX', 'SAIDX+NETCUR', 'NETCUR', 'M26B_PROXY'):
            if (label, c) in data and (label, g + '_SQ') in data:
                x, y = row(data[label, c]), row(data[label, g + '_SQ'])
                policy.append(dict(environment=g, policy=p, variant=label, **{k: x[k] - y[k] for k in x}))
    write('Levels.csv', levels)
    write('Variant_minus_Control.csv', diffs)
    write('Neutrality.csv', neutral)
    write('Policy_minus_SQ.csv', policy)
    write('Annual.csv', annual)
    print('levels', len(levels), 'diffs', len(diffs), 'policy', len(policy), 'annual', len(annual))


main()
