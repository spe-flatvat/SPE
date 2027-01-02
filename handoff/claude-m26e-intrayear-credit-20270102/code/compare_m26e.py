#!/usr/bin/env python3
"""compare_m26e.py <runs> <m26d runs> <out>: per-run levels, annual series, funding flows and independent checks.

R = research base (R_*, and the reused M-26d Sb_* originals for the four representative cases), N = R + M-26e
switches, C = M-26d integrated originals, CN = C + M-26e switches.  *_real = constant-price volume or nominal/deflator."""
import csv
import math
import sys
from pathlib import Path

csv.field_size_limit(10**9)
runs, old, out = [Path(a) for a in sys.argv[1:4]]
out.mkdir(parents=True, exist_ok=True)
REP = ['DF_M05_SQ', 'DF_M05_F', 'DF_M05_N3', 'DF_ZERO_N3']
CASES = ['%s_%s_%s' % (a, b, c) for a in ('DF', 'DFC') for b in ('M05', 'ZERO') for c in ('SQ', 'F', 'N3')]
dirs = {d.name[2:]: d for d in sorted(runs.glob('X_*')) if not d.name.startswith('X_OFF') and (d / 'Volume_Measure_Annual.csv').exists()}
for c in REP:
    dirs['R_' + c] = old / ('X_Sb_' + c)
for c in CASES:
    dirs['C_' + c] = old / ('X_C_' + c)
SECTORS = ('GOV', 'FIN', 'NFC', 'HH', 'NPISH')


def read(d, name):
    return list(csv.DictReader(open(d / (name + '.csv'))))


def by_year(d, name):
    return {int(r['year']): r for r in read(d, name)}


def f(r, k):
    v = r.get(k, '')
    return float(v) if v not in ('', None) else 0.0


def series(d):
    k, v, c = by_year(d, 'Kernel_ON_Annual'), by_year(d, 'Volume_Measure_Annual'), by_year(d, 'Credit_Annual')
    i, ca = by_year(d, 'Investment_Price_Annual'), by_year(d, 'Cash_Annual')
    bi = by_year(d, 'Bank_Income_Annual')
    g = {int(r['year']): r for r in read(d, 'Kernel_ON_Fiscal') if r['scope'] == 'GENERAL_GOVERNMENT'}
    unpaid, cut, order, deferred = {}, {}, {}, {}
    for r in read(d, 'unpaid_lines'):
        key = int(r['year']), r['payer']
        unpaid[key] = unpaid.get(key, 0.0) + f(r, 'unpaid')
    for r in read(d, 'Trade_Invoices'):
        if not r['item'].startswith('capex'):
            continue
        key = int(r['year']), r['payer']
        order[key] = order.get(key, 0.0) + f(r, 'order')
        cut[key] = cut.get(key, 0.0) + f(r, 'identified_unfulfilled') + f(r, 'supply_short')
        deferred[key] = deferred.get(key, 0.0) + f(r, 'unidentified_deferral')
    res = {}
    for y in range(2027, 2056):
        r, p, vv, cr, iv = k[y], f(k[y], 'defl'), v[y], c[y], i[y]
        x = dict(
            real_gdp=f(vv, 'real_gdp_constant_price'), capacity=f(r, 'capacity'), price_level=p,
            productive_capital=sum(f(r, 'm25e_%s_close' % a) for a in 'BNG'),
            household_disposable_real=f(r, 'HH_disposable') / p, household_consumption_demand_real=f(r, 'HH_C_desired') / p,
            market_consumption=f(vv, 'market_volume_constant_price'),
            nfc_operating_surplus_real=f(r, 'os_nfc') / p, government_debt=f(g[y], 'debt_close'),
            investment_placed_real=f(iv, 'firm_real_financed'), investment_delivered_real=f(iv, 'firm_real_formation'),
            backlog_carried=f(r, 'M26D_backlog_carried'), backlog_excluded_fin=f(r, 'M26E_backlog_excluded_fin'),
            credit_request_nfc=f(cr, 'demand_nfc'), credit_approved_nfc=f(cr, 'approved_nfc'),
            credit_executed_nfc=f(cr, 'executed_nfc'), credit_repaid_nfc=f(cr, 'principal_nfc'),
            credit_request_hh=f(cr, 'demand_hh'), credit_approved_hh=f(cr, 'approved_hh'),
            credit_executed_hh=f(cr, 'executed_hh'), credit_repaid_hh=f(cr, 'principal_hh'), hh_loans=f(cr, 'loans_hh_close'),
            credit_usable_nfc=f(r, 'CFP_usable_new_approval'), fin_profit_real=f(bi[y], 'fin_profit') / p,
            nfc_loans=f(cr, 'loans_nfc_close'), nfc_arrears_loan=f(cr, 'arrears_nfc_close'),
            fin_shortfall_unfunded=f(r, 'M26E_fin_shortfall_unfunded'), fin_draw=f(r, 'M26E_fin_draw'),
            fin_shortfall_after=f(r, 'M26E_fin_shortfall_after'),
            cb_repaid=f(cr, 'cb_repaid'), cb_interest=f(cr, 'cb_interest'), cb_loan=f(cr, 'cb_loan_close'),
            bank_equity=f(cr, 'equity_close'), bank_capital_ratio=f(cr, 'capital_ratio'),
            bank_liquidity_ratio=f(cr, 'liquidity_ratio'), bank_reserves=f(cr, 'reserves_close'),
            fin_dividends_paid=f(cr, 'dividends_paid'))
        for s in SECTORS:
            x['unpaid_new_' + s] = unpaid.get((y, s), 0.0)
            x['payables_' + s] = f(ca[y], 'pay_' + s)
            x['capex_order_' + s] = order.get((y, s), 0.0)
            x['capex_undelivered_' + s] = cut.get((y, s), 0.0)
            x['capex_delivered_unpaid_' + s] = deferred.get((y, s), 0.0)
        res[y] = x
    return res


STOCK = ('capacity', 'price_level', 'productive_capital', 'government_debt', 'nfc_loans', 'hh_loans', 'nfc_arrears_loan', 'cb_loan',
         'bank_equity', 'bank_capital_ratio', 'bank_liquidity_ratio', 'bank_reserves') + tuple('payables_' + s for s in SECTORS)


def level(s):
    d = {}
    for name in s[2027]:
        if name in STOCK:
            d[name + '_2035'], d[name + '_2055'] = s[2035][name], s[2055][name]
        else:
            d[name + '_sum'] = math.fsum(s[y][name] for y in s)
    return d


def write(name, rows):
    keys = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with open(out / name, 'w', newline='') as h:
        w = csv.DictWriter(h, fieldnames=keys, lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def check(d, tag):
    """Recompute from the CSVs; nothing here calls the model."""
    k, c = by_year(d, 'Kernel_ON_Annual'), by_year(d, 'Credit_Annual')
    loans = {}
    inv = {}
    for r in read(d, 'Trade_Invoices'):
        if r['item'].startswith('capex'):
            y = int(r['year'])
            inv[y] = inv.get(y, 0.0) + f(r, 'identified_unfulfilled') + f(r, 'supply_short')
            parts = f(r, 'cash') + f(r, 'credit') + f(r, 'undelivered') - f(r, 'order')
            loans['inv'] = max(loans.get('inv', 0.0), abs(parts))
    ip = by_year(d, 'Investment_Price_Annual')
    m = dict(expenditure_minus_gdp=0.0, net_of_undelivered=0.0, formation_identity=0.0, invoice_identity=loans.get('inv', 0.0),
             cb_repay_prior_draw=0.0, cb_interest_rate=0.0, cb_over_collateral=0.0, reserve_bridge=0.0,
             nfc_loan_roll=0.0, draw_over_shortfall=0.0, borrowed_dividend=0.0)
    for y in range(2027, 2056):
        r, cr = k[y], c[y]
        gap = f(r, 'gdp_expenditure_side') - f(r, 'gdp_nominal')
        cut = inv.get(y, 0.0)
        m['expenditure_minus_gdp'] = max(m['expenditure_minus_gdp'], abs(gap))
        m['net_of_undelivered'] = max(m['net_of_undelivered'], abs(gap - cut))
        total = sum(f(r, n) for n in ('HH_housing_inv', 'I_firm', 'I_gg', 'I_npish')) - cut
        m['formation_identity'] = max(m['formation_identity'], abs(total - f(ip[y], 'nominal_formation')))
        m['reserve_bridge'] = max(m['reserve_bridge'], abs(f(cr, 'bank_reserve_close_residual')))
        if y > 2027:
            m['cb_repay_prior_draw'] = max(m['cb_repay_prior_draw'], abs(f(cr, 'cb_repaid') - f(c[y - 1], 'cb_loan_close')))
            m['nfc_loan_roll'] = max(m['nfc_loan_roll'], abs(f(cr, 'loans_nfc_close') - f(c[y - 1], 'loans_nfc_close')
                                                             - f(cr, 'executed_nfc') + f(cr, 'principal_nfc')))
        m['cb_interest_rate'] = max(m['cb_interest_rate'], abs(f(cr, 'cb_interest') - 0.0175 * f(cr, 'cb_repaid')))
        m['cb_over_collateral'] = max(m['cb_over_collateral'], f(cr, 'cb_draw') - f(cr, 'cb_collateral_capacity'))
        m['draw_over_shortfall'] = max(m['draw_over_shortfall'], f(r, 'M26E_fin_draw') - f(r, 'M26E_fin_shortfall_unfunded'))
        if r.get('M26E_fin_draw') not in (None, ''):
            own = f(cr, 'fin_cash_before_dividend')
            m['borrowed_dividend'] = max(m['borrowed_dividend'], f(cr, 'dividend_current_paid') - max(0.0, own))
    row = dict(run=tag)
    row.update(m)
    row['strict_expenditure_check'] = 'PASS' if m['expenditure_minus_gdp'] <= 1e-6 else 'FAIL'
    row['delivery_basis_check'] = 'PASS' if m['net_of_undelivered'] <= 1e-6 else 'FAIL'
    others = [v for key, v in m.items() if key not in ('expenditure_minus_gdp', 'net_of_undelivered')]
    row['flow_checks'] = 'PASS' if max(others) <= 1e-6 else 'FAIL'
    return row


levels, annual, checks = [], [], []
for tag, d in sorted(dirs.items()):
    s = series(d)
    levels.append(dict(run=tag, **level(s)))
    annual += [dict(run=tag, year=y, **s[y]) for y in s]
    checks.append(check(d, tag))
write('Levels.csv', levels)
write('Annual.csv', annual)
write('Flow_Checks.csv', checks)
for col in ('strict_expenditure_check', 'delivery_basis_check', 'flow_checks'):
    print(col, sum(r[col] == 'PASS' for r in checks), '/', len(checks))
worst = {k: max(r[k] for r in checks) for k in checks[0] if isinstance(checks[0][k], float)}
print({k: float('%.3g' % v) for k, v in worst.items()})
