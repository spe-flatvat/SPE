#!/usr/bin/env python3
"""shocks.py <runs dir> <fixed dir> <out dir>  -- each diagnostic run minus its base case, by year."""
import csv
import sys
from pathlib import Path

csv.field_size_limit(10**9)
runs, fixed, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])


def load(d, name):
    return {int(r['year']): r for r in csv.DictReader(open(d / (name + '.csv')))}


def f(r, k):
    v = r.get(k, '')
    return float(v) if v not in ('', None) else 0.0


def series(d):
    k, v = load(d, 'Kernel_ON_Annual'), load(d, 'Volume_Measure_Annual')
    p, c = load(d, 'Corporate_Funding_Plan'), load(d, 'Credit_Annual')
    fis = {int(r['year']): r for r in csv.DictReader(open(d / 'Kernel_ON_Fiscal.csv')) if r['scope'] == 'GENERAL_GOVERNMENT'}
    out = {}
    for y in range(2027, 2056):
        r = k[y]
        d_ = f(r, 'defl')
        out[y] = dict(
            real_gdp=f(v[y], 'real_gdp_constant_price'), nominal_gdp=f(r, 'gdp_nominal'), capacity=f(r, 'capacity'),
            desired_volume=f(r, 'desired_volume'), real_volume=f(r, 'real_volume'),
            market_consumption=f(v[y], 'market_volume_constant_price'), household_disposable_real=f(r, 'HH_disposable') / d_,
            wage_bill_real=f(r, 'wage_bill') / d_, price_level=d_, operating_surplus_real=(f(r, 'os_nfc') + f(r, 'os_fin')) / d_,
            expected_demand=f(r, 'M25C_expected_demand'), target_capital=f(r, 'M25C_target'),
            replacement_wanted_nominal=f(r, 'F_repl_wanted'), expansion_wanted_nominal=f(r, 'F_exp_wanted'),
            firm_investment_real=f(r, 'capital_firm_real'), rationed_firm_real=f(r, 'RAT_unrealised_I_firm') / d_,
            productive_capital_close=sum(f(r, 'm25e_%s_close' % a) for a in 'BNG'),
            government_investment_real=f(r, 'capital_government_real'), delivery_ratio=f(r, 'F_delivery_ratio'),
            self_funds=f(p[y], 'investment_self_funds'), credit_request=f(p[y], 'credit_request'),
            credit_approved=f(c[y], 'approved_nfc'), credit_executed=f(c[y], 'executed_nfc'),
            credit_repaid=f(r, 'credit_paid_nfc'), nfc_loans=f(r, 'LOAN_L_NFC'),
            government_debt=f(fis[y], 'debt_close') if 'debt_close' in fis[y] else 0.0)
    return out


def main():
    rows, summary = [], []
    for run in sorted(runs.glob('X_S_*')):
        name = run.name[4:]
        tag, case = name.split('_', 1)
        a, b = series(run), series(fixed / ('X_' + case))
        keys = list(a[2027])
        for y in range(2027, 2056):
            rows.append(dict(shock=tag, case=case, year=y, **{k: a[y][k] - b[y][k] for k in keys}))
        flows = ['real_gdp', 'desired_volume', 'market_consumption', 'household_disposable_real', 'wage_bill_real',
                 'firm_investment_real', 'rationed_firm_real', 'government_investment_real', 'credit_request',
                 'credit_executed']
        pre = max(abs(a[y][k] - b[y][k]) for y in range(2027, 2030) for k in keys)
        for y in (2030, 2031, 2032, 2035, 2036, 2045, 2055):
            summary.append(dict(shock=tag, case=case, horizon=str(y), max_abs_diff_before_2030=pre,
                                **{k: a[y][k] - b[y][k] for k in keys}))
        summary.append(dict(shock=tag, case=case, horizon='CUM_2030_2055', max_abs_diff_before_2030=pre,
                            **{k: (sum(a[y][k] - b[y][k] for y in range(2030, 2056)) if k in flows else '') for k in keys}))
    for name, data in (('Shock_Response_Annual.csv', rows), ('Shock_Response_Summary.csv', summary)):
        with open(out / name, 'w', newline='') as h:
            w = csv.DictWriter(h, fieldnames=list(data[0]), lineterminator='\n')
            w.writeheader()
            w.writerows(data)
    print(len(rows), len(summary))


main()
