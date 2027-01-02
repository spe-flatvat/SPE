#!/usr/bin/env python3
"""compare_m26g.py <runs> <orig> <out> <job files...>: annual series, levels, differences and checks recomputed from saved CSVs.

<runs> holds the M-26g runs; <orig> holds the reused M-26e originals X_N_<case> (= research base R).  Nothing here calls the model.
*_real = constant-price volume or nominal/deflator, trillion yen."""
import csv
import math
import sys
from pathlib import Path

csv.field_size_limit(10**9)
runs, orig, out = [Path(a) for a in sys.argv[1:4]]
out.mkdir(parents=True, exist_ok=True)
CASES = ['%s_%s_%s' % (a, b, c) for a in ('DF', 'DFC') for b in ('M05', 'ZERO') for c in ('SQ', 'F', 'N3')]
REPS = ('DF_M05_SQ', 'DF_M05_F', 'DF_ZERO_N3')
dirs = {d.name[2:]: d for d in sorted(runs.glob('X_*')) if not d.name.startswith('X_R_') and (d / 'Volume_Measure_Annual.csv').exists()}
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
        pgdp, pc = f(vv, 'gdp_deflator_constant_price'), f(vv, 'market_price_index')
        comp, wage = f(r, 'comp_total'), f(r, 'wage_bill')
        res[y] = dict(
            nominal_gdp=f(vv, 'gdp_nominal'), real_gdp=real, real_gdp_engine=f(vv, 'real_gdp_current'),
            gdp_deflator=pgdp, price_core=p, consumption_price=pc, tax_price_factor=f(vv, 'price_factor'),
            nominal_household_disposable=f(r, 'HH_disposable'),
            household_disposable_real=f(r, 'HH_disposable') / pc,
            household_disposable_real_core=f(r, 'HH_disposable') / p,
            market_consumption=f(vv, 'market_volume_constant_price'),
            market_consumption_nominal=f(vv, 'market_consumption_nominal'),
            household_saving_ratio=f(r, 'HH_saving') / f(r, 'HH_disposable'),
            household_deposits=f(r, 'DEP_HH'),
            nominal_compensation=comp, real_wage_per_worker_man_yen=wage / pc / labor * 1e8,
            real_wage_core_man_yen=wage / p / labor * 1e8,
            unit_labour_cost=comp / real,
            labour_share=comp / f(r, 'gdp_nominal'),
            corporate_operating_surplus_nominal=f(r, 'os_nfc') + f(r, 'os_fin'),
            corporate_operating_surplus_real=(f(r, 'os_nfc') + f(r, 'os_fin')) / pgdp,
            investment_placed_real=f(iv, 'firm_real_financed'), investment_delivered_real=f(iv, 'firm_real_formation'),
            backlog_carried=f(r, 'M26D_backlog_carried'),
            productive_capital=sum(f(r, 'm25e_%s_close' % a) for a in 'BNG'),
            labour_million=labor / 1e6, labour_productivity_man_yen=real / labor * 1e8,
            capacity=f(r, 'capacity'), utilisation=real / f(r, 'capacity'),
            unmet_demand_real=max(0.0, f(r, 'research_desired_volume') - f(r, 'research_realized_volume')),
            shortage=f(r, 'M26D_shortage'),
            credit_request_nfc=f(cr, 'demand_nfc'), credit_approved_nfc=f(cr, 'approved_nfc'),
            credit_executed_nfc=f(cr, 'executed_nfc'), government_debt=f(g[y], 'debt_close'),
            government_tax=f(g[y], 'tax'))
    return res


STOCK = ('gdp_deflator', 'price_core', 'consumption_price', 'tax_price_factor', 'productive_capital', 'government_debt',
         'backlog_carried', 'capacity', 'household_deposits')
RATE = ('household_saving_ratio', 'real_wage_per_worker_man_yen', 'real_wage_core_man_yen', 'unit_labour_cost',
        'labour_share', 'labour_million', 'labour_productivity_man_yen', 'utilisation', 'shortage')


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

# representative cases: every variant against its reference, shocks against their own base, interactions
REF = dict(C='R', Tr='R', Dh='R', Nb='R', Pa='R', Pk='R', PkC='Pk', Cw='C')
SHOCKS = ('VT', 'CS', 'WG', 'DM', 'TF')
for s in SHOCKS:
    REF['R' + s], REF['C' + s] = 'R', 'C'
rows, inter = [], []
for c in REPS:
    for v, ref in REF.items():
        a, b = v + '_' + c, ref + '_' + c
        if a in levels and b in levels:
            rows.append(dict(case=c, variant=v, reference=ref, **diff(a, b)))
    terms = {'taxreal_x_deflhist': [('C', 1), ('Tr', -1), ('Dh', -1), ('R', 1)],
             'switches_x_price_coefficient': [('PkC', 1), ('Pk', -1), ('C', -1), ('R', 1)]}
    for s in SHOCKS:
        terms['switches_x_shock_' + s] = [('C' + s, 1), ('C', -1), ('R' + s, -1), ('R', 1)]
    for name, parts in terms.items():
        if all(p + '_' + c in levels for p, _ in parts):
            inter.append(dict(case=c, term=name, **{k: sum(s * levels[p + '_' + c][k] for p, s in parts)
                                                   for k in levels['R_' + c]}))
write('Variant_minus_Reference.csv', rows)
write('Interaction.csv', inter)

# shock propagation: annual deviation from the own base, and proof that the input reached its entry point
PROOF = dict(VT='tax_price_factor', CS='price_core', WG='nominal_compensation', DM='nominal_household_disposable',
             TF='capacity')
rows, proof = [], []
for c in REPS:
    for s in SHOCKS:
        for run in ('R', 'C'):
            a, b = run + s + '_' + c, run + '_' + c
            if a not in data:
                continue
            for y in range(2027, 2056):
                rows.append(dict(case=c, shock=s, rule=run, year=y, **{
                    k: data[a][y][k] - data[b][y][k] for k in data[a][y]}))
            k = PROOF[s]
            proof.append(dict(case=c, shock=s, rule=run, entry_point=k,
                              before_2029=max(abs(data[a][y][k] - data[b][y][k]) for y in (2027, 2028, 2029)),
                              base_2030=data[b][2030][k], shocked_2030=data[a][2030][k],
                              change_2030_percent=100 * (data[a][2030][k] / data[b][2030][k] - 1)))
write('Shock_Deviation_Annual.csv', rows)
write('Shock_Reached.csv', proof)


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
    m['real_income_rule'] = 0.0
    real = {y: f(k[y], 'HH_native_cash_current') / f(k[y], 'HH_m26g_price_level')
            for y in k if k[y].get('HH_m26g_price_level') not in (None, '')}
    for y in real:
        if y - 2 in real:
            want = f(k[y], 'HH_m26g_price_level') * (0.5 * real[y] + 0.3 * real[y - 1] + 0.2 * real[y - 2])
            m['real_income_rule'] = max(m['real_income_rule'], abs(want - f(k[y], 'HH_native_permanent')))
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
