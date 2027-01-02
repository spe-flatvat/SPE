#!/usr/bin/env python3
"""compare_m26f.py <runs> <orig> <out>: annual series, levels, differences and checks recomputed from saved CSVs.

<runs> holds the M-26f runs (X_C_*, X_Ls_*, ...); <orig> holds the reused M-26e originals X_N_<case>
(R = N: the M-26e candidate equals the new research base, see Report.md).  Nothing here calls the model.
*_real = constant-price volume or nominal/deflator, trillion yen."""
import csv
import math
import sys
from pathlib import Path

csv.field_size_limit(10**9)
runs, orig, out = [Path(a) for a in sys.argv[1:4]]
out.mkdir(parents=True, exist_ok=True)
CASES = ['%s_%s_%s' % (a, b, c) for a in ('DF', 'DFC') for b in ('M05', 'ZERO') for c in ('SQ', 'F', 'N3')]
REPS = ('DF_M05_SQ', 'DF_ZERO_N3')
dirs = {d.name[2:]: d for d in sorted(runs.glob('X_*')) if not d.name.startswith(('X_OFF', 'X_R_')) and (d / 'Volume_Measure_Annual.csv').exists()}
for c in CASES:
    dirs['R_' + c] = orig / ('X_N_' + c)


def read(d, name):
    with open(d / (name + '.csv')) as h:
        return list(csv.DictReader(h))


def by_year(d, name):
    return {int(r['year']): r for r in read(d, name)}


def f(r, k):
    v = r.get(k, '')
    return float(v) if v not in ('', None) else 0.0


def series(d):
    k, v, c = by_year(d, 'Kernel_ON_Annual'), by_year(d, 'Volume_Measure_Annual'), by_year(d, 'Credit_Annual')
    i = by_year(d, 'Investment_Price_Annual')
    g = {int(r['year']): r for r in read(d, 'Kernel_ON_Fiscal') if r['scope'] == 'GENERAL_GOVERNMENT'}
    res = {}
    for y in range(2027, 2056):
        r, vv, cr, iv = k[y], v[y], c[y], i[y]
        p, labor = f(r, 'defl'), f(r, 'labor')
        real = f(vv, 'real_gdp_constant_price')
        aug = f(r, 'M26D_augmentation')
        res[y] = dict(
            nominal_gdp=f(vv, 'gdp_nominal'), real_gdp=real, gdp_deflator=f(vv, 'gdp_deflator_constant_price'),
            household_disposable_real=f(r, 'HH_disposable') / p, market_consumption=f(vv, 'market_volume_constant_price'),
            real_wage_per_worker_man_yen=f(r, 'wage_bill') / p / labor * 1e8,
            labour_share=f(r, 'comp_total') / f(r, 'gdp_nominal'),
            corporate_operating_surplus_real=(f(r, 'os_nfc') + f(r, 'os_fin')) / p,
            firm_replacement_real=f(r, 'capital_firm_replacement_real'), firm_expansion_real=f(r, 'capital_firm_expansion_real'),
            labour_saving_delivered=f(r, 'M26D_ls_delivered'), investment_placed_real=f(iv, 'firm_real_financed'),
            investment_delivered_real=f(iv, 'firm_real_formation'), backlog_carried=f(r, 'M26D_backlog_carried'),
            productive_capital=sum(f(r, 'm25e_%s_close' % a) for a in 'BNG'),
            labour_saving_stock_effective=f(r, 'M26D_ls_stock'), labour_saving_stock_book=f(r, 'M26D_ls_book'),
            labour_million=labor / 1e6, augmentation=aug, effective_labour_million=labor * (1 + aug) / 1e6,
            labour_productivity_man_yen=real / labor * 1e8, capacity=f(r, 'capacity'),
            utilisation=real / f(r, 'capacity'), shortage=f(r, 'M26D_shortage'),
            wage_premium=f(r, 'M26D_wage_premium'),
            credit_request_nfc=f(cr, 'demand_nfc'), credit_approved_nfc=f(cr, 'approved_nfc'),
            credit_executed_nfc=f(cr, 'executed_nfc'), government_debt=f(g[y], 'debt_close'))
    return res


STOCK = ('gdp_deflator', 'productive_capital', 'labour_saving_stock_effective', 'labour_saving_stock_book',
         'government_debt', 'backlog_carried', 'capacity', 'augmentation')
RATE = ('real_wage_per_worker_man_yen', 'labour_share', 'labour_million', 'effective_labour_million',
        'labour_productivity_man_yen', 'utilisation', 'shortage', 'wage_premium')


def level(s):
    d = {}
    for name in s[2027]:
        if name in STOCK or name in RATE:
            d[name + '_2035'], d[name + '_2055'] = s[2035][name], s[2055][name]
        else:
            d[name + '_2035'], d[name + '_2055'] = s[2035][name], s[2055][name]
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


data = {tag: series(d) for tag, d in dirs.items()}
levels = {tag: level(s) for tag, s in data.items()}
write('Annual.csv', [dict(run=tag, year=y, **s[y]) for tag, s in sorted(data.items()) for y in s])
write('Levels.csv', [dict(run=tag, **levels[tag]) for tag in sorted(levels)])


def diff(a, b):
    return {k: levels[a][k] - levels[b][k] for k in levels[a]}


write('Candidate_minus_Base.csv', [dict(case=c, **diff('C_' + c, 'R_' + c)) for c in CASES if 'C_' + c in levels])
rows = []
for run in ('R', 'C'):
    for c in CASES:
        if c.endswith('_SQ'):
            continue
        sq = c.rsplit('_', 1)[0] + '_SQ'
        if run + '_' + c in levels and run + '_' + sq in levels:
            rows.append(dict(scenario=run, case=c, **diff(run + '_' + c, run + '_' + sq)))
write('Policy_minus_SQ.csv', rows)

# representative cases: every variant against its reference, and interactions as differences of differences
REF = dict(Ls='R', Lb='Ls', Lw='Ls', C='R', Zn='R', Plo='C', Phi='C', Rlo='C', Rhi='C', Drob='C', Dsw='C', Dav='C',
           Lag='C', Rw='R', Cw='C', RD='R', CD='C', RL='R', CL='C')
rows, inter = [], []
for c in REPS:
    for v, ref in REF.items():
        a, b = v + '_' + c, ref + '_' + c
        if a in levels and b in levels:
            rows.append(dict(case=c, variant=v, reference=ref, **diff(a, b)))
    terms = {'wage_x_labour_saving': [('Cw', 1), ('C', -1), ('Rw', -1), ('R', 1)],
             'demand_x_labour_saving': [('CD', 1), ('C', -1), ('RD', -1), ('R', 1)],
             'labour_shortage_x_labour_saving': [('CL', 1), ('C', -1), ('RL', -1), ('R', 1)],
             'book_x_base_fix': [('C', 1), ('Lb', -1), ('Lw', -1), ('Ls', 1)]}
    for name, parts in terms.items():
        if all(p + '_' + c in levels for p, _ in parts):
            inter.append(dict(case=c, term=name, **{k: sum(s * levels[p + '_' + c][k] for p, s in parts)
                                                   for k in levels['R_' + c]}))
write('Variant_minus_Reference.csv', rows)
write('Interaction.csv', inter)


def check(d, tag):
    """Accounting, strict GDP, funding flow, capital and time-order checks from the CSVs only."""
    k, c = by_year(d, 'Kernel_ON_Annual'), by_year(d, 'Credit_Annual')
    ip = by_year(d, 'Investment_Price_Annual')
    inv, m = {}, dict(expenditure_minus_gdp=0.0, net_of_undelivered=0.0, formation_identity=0.0, invoice_identity=0.0,
                      reserve_bridge=0.0, nfc_loan_roll=0.0, asset_roll=0.0, ls_stock_roll=0.0, ls_book_roll=0.0,
                      backlog_handoff=0.0, held_over_book=0.0, target_rule=0.0, negative=0.0)
    for r in read(d, 'Trade_Invoices'):
        if r['item'].startswith('capex'):
            y = int(r['year'])
            inv[y] = inv.get(y, 0.0) + f(r, 'identified_unfulfilled') + f(r, 'supply_short')
            m['invoice_identity'] = max(m['invoice_identity'],
                                        abs(f(r, 'cash') + f(r, 'credit') + f(r, 'undelivered') - f(r, 'order')))
    env = SETTINGS.get(tag, {})
    delta_s = float(env.get('SPE_M26D_DELTA_S', 0.20))
    theta = float(env.get('SPE_M26D_LABORSAVE', 0) or 0)
    for y in range(2027, 2056):
        r, cr = k[y], c[y]
        gap = f(r, 'gdp_expenditure_side') - f(r, 'gdp_nominal')
        cut = inv.get(y, 0.0)
        m['expenditure_minus_gdp'] = max(m['expenditure_minus_gdp'], abs(gap))
        m['net_of_undelivered'] = max(m['net_of_undelivered'], abs(gap - cut))
        total = sum(f(r, n) for n in ('HH_housing_inv', 'I_firm', 'I_gg', 'I_npish')) - cut
        m['formation_identity'] = max(m['formation_identity'], abs(total - f(ip[y], 'nominal_formation')))
        m['reserve_bridge'] = max(m['reserve_bridge'], abs(f(cr, 'bank_reserve_close_residual')))
        m['asset_roll'] = max(m['asset_roll'], abs(f(r, 'm25e_asset_residual')))
        m['negative'] = max(m['negative'], -min(f(r, 'M26D_ls_stock'), f(r, 'M26D_ls_book'), f(r, 'M26D_backlog_carried'),
                                               f(r, 'M26D_ls_delivered')))
        if r.get('M26F_held_stock') not in (None, ''):
            m['held_over_book'] = max(m['held_over_book'], f(r, 'M26F_held_stock') - f(r, 'M26D_ls_book'))
        if theta and r.get('M26D_phi_target') not in (None, ''):
            rent = f(k[2027], 'm25e_rent_share')   # opening share s0, held constant in the formulas
            need = (1 + f(r, 'M26D_shortage')) ** ((1 - rent) / 0.65) - 1
            m['target_rule'] = max(m['target_rule'], abs(f(r, 'M26D_phi_target')
                                                         - min(theta * need, f(r, 'M26D_phi_profitable'))))
        if y > 2027:
            prev = k[y - 1]
            m['nfc_loan_roll'] = max(m['nfc_loan_roll'], abs(f(cr, 'loans_nfc_close') - f(c[y - 1], 'loans_nfc_close')
                                                             - f(cr, 'executed_nfc') + f(cr, 'principal_nfc')))
            if r.get('M26D_ls_stock') not in (None, ''):
                m['ls_stock_roll'] = max(m['ls_stock_roll'], abs(
                    f(r, 'M26D_ls_stock') - f(prev, 'M26D_ls_stock') * (1 - delta_s) - f(prev, 'M26D_ls_delivered')))
                # book depreciation rate is the model's ordinary rate of the previous year
                m['ls_book_roll'] = max(m['ls_book_roll'], f(r, 'M26D_ls_book') - f(prev, 'M26D_ls_book')
                                        - f(prev, 'M26D_ls_delivered'))
                m['backlog_handoff'] = max(m['backlog_handoff'], abs(f(r, 'M26D_backlog_open')
                                                                     - f(prev, 'M26D_backlog_carried')))
    row = dict(run=tag)
    row.update(m)
    row['strict_expenditure_check'] = 'PASS' if m['expenditure_minus_gdp'] <= 1e-6 else 'FAIL'
    row['delivery_basis_check'] = 'PASS' if m['net_of_undelivered'] <= 1e-6 else 'FAIL'
    others = [v for key, v in m.items() if key not in ('expenditure_minus_gdp', 'net_of_undelivered')]
    row['flow_capital_time_checks'] = 'PASS' if max(others) <= 1e-6 else 'FAIL'
    return row


SETTINGS = {}
for path in sys.argv[4:]:
    for line in open(path):
        if line.strip():
            tag, _, *kv = line.split()
            SETTINGS[tag] = dict(x.split('=', 1) for x in kv)
rows = [check(d, tag) for tag, d in sorted(dirs.items())]
write('Checks_All_Runs.csv', rows)
print('runs', len(rows))
for key in ('strict_expenditure_check', 'delivery_basis_check', 'flow_capital_time_checks'):
    print(key, sum(r[key] == 'PASS' for r in rows), '/', len(rows))
print({k: float('%.3g' % max(r[k] for r in rows)) for k in rows[0] if k != 'run' and not k.endswith(('check', 'checks'))})
