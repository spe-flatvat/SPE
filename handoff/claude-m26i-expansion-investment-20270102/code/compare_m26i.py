#!/usr/bin/env python3
"""compare_m26i.py <runs> <prior> <out> <job files...>: annual series, differences and checks from saved CSVs only.

<runs>  = M-26i runs.  <prior> = fixed originals restored from the M-26h index (R, C, CK and CK shocks).
Labels: CK = M-26h representative candidate (reused), C, R; M = CK + supply-wedge fix + real user cost 0.25.
*_real = constant-price volume or nominal / deflator, trillion yen.  Nothing here calls the model."""
import csv
import math
import sys
from pathlib import Path

csv.field_size_limit(10**9)
runs, prior, out = [Path(a) for a in sys.argv[1:4]]
out.mkdir(parents=True, exist_ok=True)
HERE = Path(__file__).resolve().parent
G = HERE / 'm26g_compare.py' if (HERE / 'm26g_compare.py').exists() else Path('/home/claude/m26g/code/compare_m26g.py')
GS = G.read_text()
CASES = ['%s_%s_%s' % (a, b, c) for a in ('DF', 'DFC') for b in ('M05', 'ZERO') for c in ('SQ', 'F', 'N3')]
REPS = ('DF_M05_SQ', 'DF_M05_F', 'DF_ZERO_N3')
SHOCKS = ('VT', 'CS', 'WG', 'DM', 'TF')
dirs = {d.name[2:]: d for d in sorted(runs.glob('X_*')) if not d.name.startswith('X_OFF') and (d / 'Volume_Measure_Annual.csv').exists()}
for d in sorted(prior.glob('X_*')):
    label = d.name[2:].split('_')[0]
    if label in ('R', 'C', 'CK') or label.startswith('CK') and label[2:] in SHOCKS:
        if (d / 'Volume_Measure_Annual.csv').exists():
            dirs[d.name[2:]] = d
exec(GS[GS.index('def read(d, name):'):GS.index('def series(d):')])
exec(GS[GS.index('def check(d, tag):'):GS.index('SETTINGS = {}')])


def opt(row, name):
    v = row.get(name, '')
    return float(v) if v not in (None, '') else float('nan')


def series(d):
    k, v, c = by_year(d, 'Kernel_ON_Annual'), by_year(d, 'Volume_Measure_Annual'), by_year(d, 'Credit_Annual')
    i = by_year(d, 'Investment_Price_Annual')
    g = {int(r['year']): r for r in read(d, 'Kernel_ON_Fiscal') if r['scope'] == 'GENERAL_GOVERNMENT'}
    interest = {}
    for r in read(d, 'Bank_Interest_Invoices'):
        key = int(r['year']), r['payer'], r['payee'], r['kind']
        interest[key] = interest.get(key, 0.0) + float(r['accrued'])
    res = {}
    for y in range(2027, 2056):
        r, vv, cr, iv = k[y], v[y], c[y], i[y]
        p = f(r, 'defl')
        prev = f(k[y - 1], 'defl') if y - 1 in k else float(1.0345)
        inflation = p / prev - 1.0
        real = f(vv, 'real_gdp_constant_price')
        pgdp, pc = f(vv, 'gdp_deflator_constant_price'), f(vv, 'market_price_index')
        pinv, formation = f(iv, 'investment_price'), f(iv, 'firm_real_formation')
        nfc_int = interest.get((y, 'NFC', 'FIN', 'loan'), 0.0)
        os_nfc = f(r, 'os_nfc')
        res[y] = dict(
            nominal_gdp=f(vv, 'gdp_nominal'), real_gdp=real, real_gdp_invprice=real - (f(r, 'I_firm') / p - formation),
            gdp_deflator=pgdp, consumption_price=pc, investment_price=pinv, inflation_core=inflation,
            household_disposable_real=f(r, 'HH_disposable') / pc, market_consumption=f(vv, 'market_volume_constant_price'),
            operating_surplus_real=(f(r, 'os_nfc') + f(r, 'os_fin')) / pgdp, operating_surplus_nfc=os_nfc,
            demand_desired=f(r, 'research_desired_volume'), demand_realized=f(r, 'research_realized_volume'),
            demand_unmet=max(0.0, f(r, 'research_desired_volume') - f(r, 'research_realized_volume')),
            consumption_unmet=f(r, 'RAT_unrealised_C_hh') / p, firm_investment_unmet=f(r, 'RAT_unrealised_I_firm') / p,
            export_unmet=f(r, 'RAT_unrealised_X') / p, government_unexecuted=f(r, 'STRUCT_gov_unexecuted') / p,
            ration_ratio=f(r, 'RAT_scale'), firm_fill=opt(r, 'M26I_firm_fill'), household_fill=opt(r, 'M26I_household_fill'),
            expected_demand=opt(r, 'M25C_expected_demand'), expected_sales=opt(r, 'research_expected_sales'),
            lagged_return=opt(r, 'research_lagged_return'), return_factor=opt(r, 'research_return_factor'),
            target_capital=opt(r, 'M25C_target'), target_profit_side=opt(r, 'STRUCT_k_supply'),
            target_demand_side=opt(r, 'STRUCT_k_demand'), capital_for_gap=opt(r, 'M25C_capital_for_gap'),
            replacement_wanted=f(r, 'M25C_gross_wanted') - f(r, 'M25C_expansion_wanted'),
            expansion_wanted=f(r, 'M25C_expansion_wanted'), investment_placed_real=f(iv, 'firm_real_financed'),
            investment_delivered_real=formation, backlog_carried=f(r, 'M26D_backlog_carried'),
            productive_capital=sum(f(r, 'm25e_%s_close' % a) for a in 'BNG'), capacity=f(r, 'capacity'),
            labour_million=f(r, 'labor') / 1e6,
            credit_request_nfc=f(cr, 'demand_nfc'), credit_approved_nfc=f(cr, 'approved_nfc'),
            credit_executed_nfc=f(cr, 'executed_nfc'), nfc_loans=f(r, 'LOAN_L_NFC'),
            government_debt=f(g[y], 'debt_close'), government_debt_ratio=f(g[y], 'debt_close') / f(vv, 'gdp_nominal'),
            real_loan_rate=0.0061 - inflation, real_deposit_rate=0.0056 - inflation, nfc_loan_interest=nfc_int,
            nfc_interest_over_surplus=nfc_int / os_nfc if os_nfc else float('nan'),
            pi_expected=opt(r, 'M26I_pi_expected'), user_cost=opt(r, 'M26I_user_cost'),
            uc_floor_hit=opt(r, 'M26I_uc_floor_hit'), ratio_multiplier=opt(r, 'M26I_ratio_multiplier'),
            supply_wedge=opt(r, 'M26I_supply_wedge'))
    return res


STOCK = ('gdp_deflator', 'consumption_price', 'investment_price', 'productive_capital', 'government_debt', 'capacity',
         'backlog_carried', 'nfc_loans', 'target_capital', 'target_profit_side', 'target_demand_side', 'capital_for_gap')
RATE = ('inflation_core', 'ration_ratio', 'firm_fill', 'household_fill', 'lagged_return', 'return_factor',
        'government_debt_ratio', 'real_loan_rate', 'real_deposit_rate', 'nfc_interest_over_surplus', 'pi_expected',
        'user_cost', 'uc_floor_hit', 'ratio_multiplier', 'labour_million')


def level(s):
    d = {}
    for name in s[2027]:
        d[name + '_2035'], d[name + '_2055'] = s[2035][name], s[2055][name]
        if name in RATE:
            d[name + '_mean'] = math.fsum(s[y][name] for y in s) / len(s)
        elif name not in STOCK:
            d[name + '_sum'] = math.fsum(s[y][name] for y in s)
    d['years_with_expansion'] = sum(s[y]['expansion_wanted'] > 1e-9 for y in s)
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


write('Candidate_minus_Base.csv', [dict(pair=a + '-' + b, case=c, **diff(a + '_' + c, b + '_' + c))
                                   for a, b in (('M', 'CK'), ('CK', 'R')) for c in CASES])
rows = []
for run in ('R', 'CK', 'M'):
    for c in CASES:
        sq = c.rsplit('_', 1)[0] + '_SQ'
        if not c.endswith('_SQ'):
            rows.append(dict(scenario=run, case=c, **diff(run + '_' + c, run + '_' + sq)))
write('Policy_minus_SQ.csv', rows)
REF = dict(W='CK', M='W', U50='W', U100='W', AF='M', AFW='W', SYMALL='M', GOV='M', REPL='M', SIG0='M', K70='M',
           DES='M', EXP='M', WVT='W')
for s in SHOCKS:
    REF['M' + s] = 'M'
    REF['CK' + s] = 'CK'
rows = []
for c in REPS:
    for v, ref in REF.items():
        a, b = v + '_' + c, ref + '_' + c
        if a in levels and b in levels:
            rows.append(dict(case=c, variant=v, reference=ref, **diff(a, b)))
write('Variant_minus_Reference.csv', rows)
inter = []
for c in REPS:
    terms = {'user_cost_x_invest_first': [('AF', 1), ('M', -1), ('AFW', -1), ('W', 1)]}
    for s in SHOCKS:
        terms['m26i_x_shock_' + s] = [('M' + s, 1), ('M', -1), ('CK' + s, -1), ('CK', 1)]
    for name, parts in terms.items():
        if all(p + '_' + c in levels for p, _ in parts):
            inter.append(dict(case=c, term=name, **{k: sum(s * levels[p + '_' + c][k] for p, s in parts)
                                                   for k in levels['R_' + c]}))
write('Interaction.csv', inter)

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
    print(key, sum(r[key] == 'PASS' for r in rows), '/', len(rows), [r['run'] for r in rows if r[key] != 'PASS'][:8])
print({k: float('%.3g' % max(r[k] for r in rows)) for k in rows[0] if k != 'run' and not k.endswith(('check', 'checks'))})

sys.path.insert(0, '/home/claude/m26h/code')
sys.path.insert(0, str(HERE))
import price_identity as PI  # noqa: E402

rows = []
for tag, d in sorted(dirs.items()):
    label = tag.split('_')[0]
    kappa = .08 if label in ('R', 'C') else .26
    years = (2030, 2031) if label.endswith('CS') else ()
    worst, year = PI.residual(d, kappa, None, shock_years=years)
    rows.append(dict(run=tag, kappa=kappa, max_abs_residual=worst, worst_year=year or '',
                     result='PASS' if worst <= 1e-9 else 'DIFFERS'))
write('Price_Identity.csv', rows)
print('price identity', sum(r['result'] == 'PASS' for r in rows), '/', len(rows), [r for r in rows if r['result'] != 'PASS'][:4])
