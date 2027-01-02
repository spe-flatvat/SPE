#!/usr/bin/env python3
"""compare_m26h.py <runs> <prior> <out> <job files...>: annual series, differences and checks from saved CSVs only.

<runs> = M-26h runs; <prior> = reused fixed originals (M-26e N_<case> = research base R; M-26g C_, Pk_, PkC_, C-shocks).
Labels: R base, C = R+TAXREAL+DEFLHIST, K = R+price coefficient 0.26, CK = C+0.26, CKSL = CK+symmetric slack.
*_real = constant-price volume or nominal / deflator, trillion yen.  Nothing here calls the model."""
import csv
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
csv.field_size_limit(10**9)
runs, prior, out = [Path(a) for a in sys.argv[1:4]]
out.mkdir(parents=True, exist_ok=True)
G = (HERE / 'm26g_compare.py') if (HERE / 'm26g_compare.py').exists() else Path('/home/claude/m26g/code/compare_m26g.py')
GS = G.read_text()
CASES = ['%s_%s_%s' % (a, b, c) for a in ('DF', 'DFC') for b in ('M05', 'ZERO') for c in ('SQ', 'F', 'N3')]
REPS = ('DF_M05_SQ', 'DF_M05_F', 'DF_ZERO_N3')
SHOCKS = ('VT', 'CS', 'WG', 'DM', 'TF')
dirs = {d.name[2:]: d for d in sorted(runs.glob('X_*')) if not d.name.startswith('X_OFF') and (d / 'Volume_Measure_Annual.csv').exists()}
for c in CASES:
    dirs['R_' + c] = prior / ('X_N_' + c)
    dirs['C_' + c] = prior / ('X_C_' + c)
for c in REPS:
    dirs['K_' + c] = prior / ('X_Pk_' + c)
    dirs['CK_' + c] = prior / ('X_PkC_' + c)
for c in ('DF_M05_SQ', 'DF_ZERO_N3'):
    for s in SHOCKS:
        dirs['C%s_%s' % (s, c)] = prior / ('X_C%s_%s' % (s, c))
# functions shared with M-26g: read, by_year, f, check (accounting / GDP / capital / time-order checks)
exec(GS[GS.index('def read(d, name):'):GS.index('def series(d):')])
exec(GS[GS.index('def check(d, tag):'):GS.index('SETTINGS = {}')])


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
        comp = f(r, 'comp_total')
        pinv, formation = f(iv, 'investment_price'), f(iv, 'firm_real_formation')
        out_d, cap, want = f(r, 'b10_output'), f(r, 'capacity'), f(r, 'b10_desired')
        prev = f(k[y - 1], 'defl') if y - 1 in k else None
        res[y] = dict(
            nominal_gdp=f(vv, 'gdp_nominal'), real_gdp=real, real_gdp_invprice=real - (f(r, 'I_firm') / p - formation),
            real_gdp_engine=f(vv, 'real_gdp_current'), gdp_deflator=pgdp, price_core=p, consumption_price=pc,
            investment_price=pinv, inflation_core=math.log(p / prev) if prev else 0.0,
            nominal_household_disposable=f(r, 'HH_disposable'), household_disposable_real=f(r, 'HH_disposable') / pc,
            real_wage_per_worker_man_yen=f(r, 'wage_bill') / pc / labor * 1e8, labour_share=comp / f(r, 'gdp_nominal'),
            corporate_operating_surplus_real=(f(r, 'os_nfc') + f(r, 'os_fin')) / pgdp,
            market_consumption=f(vv, 'market_volume_constant_price'),
            consumption_desired=f(vv, 'desired_nominal') / pc, consumption_unmet=f(r, 'RAT_unrealised_C_hh') / p,
            housing_unmet=f(r, 'RAT_unrealised_I_hh') / p, firm_investment_unmet=f(r, 'RAT_unrealised_I_firm') / p,
            export_unmet=f(r, 'RAT_unrealised_X') / p, government_unexecuted=f(r, 'STRUCT_gov_unexecuted') / p,
            government_demand=(f(r, 'G_cash') + f(r, 'I_gg')) / p, exports=f(r, 'X') / p, imports=f(r, 'M') / p,
            demand_desired=want, demand_unmet=max(0.0, f(r, 'research_desired_volume') - f(r, 'research_realized_volume')),
            excess_demand_ratio=(want - cap) / out_d, ration_ratio=f(r, 'RAT_scale'), utilisation=real / cap,
            investment_wanted=f(r, 'M26D_wanted_real'), investment_expansion_wanted=f(r, 'M25C_expansion_wanted'),
            investment_placed_real=f(iv, 'firm_real_financed'), investment_delivered_real=formation,
            backlog_carried=f(r, 'M26D_backlog_carried'),
            productive_capital=sum(f(r, 'm25e_%s_close' % a) for a in 'BNG'), capacity=cap, labour_million=labor / 1e6,
            household_deposits=f(r, 'DEP_HH'),
            credit_request_nfc=f(cr, 'demand_nfc'), credit_approved_nfc=f(cr, 'approved_nfc'),
            credit_executed_nfc=f(cr, 'executed_nfc'), government_debt=f(g[y], 'debt_close'), government_tax=f(g[y], 'tax'),
            government_debt_ratio=f(g[y], 'debt_close') / f(vv, 'gdp_nominal'))
    return res


STOCK = ('gdp_deflator', 'price_core', 'consumption_price', 'investment_price', 'productive_capital', 'government_debt',
         'backlog_carried', 'capacity', 'household_deposits')
RATE = ('inflation_core', 'real_wage_per_worker_man_yen', 'labour_share', 'labour_million', 'excess_demand_ratio',
        'ration_ratio', 'utilisation', 'government_debt_ratio')


def level(s):
    d = {}
    for name in s[2027]:
        d[name + '_2035'], d[name + '_2055'] = s[2035][name], s[2055][name]
        if name in RATE:
            d[name + '_mean'] = math.fsum(s[y][name] for y in s) / len(s)
        elif name not in STOCK:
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


write('Candidate_minus_Base.csv', [dict(pair=a + '-' + b, case=c, **diff(a + '_' + c, b + '_' + c))
                                   for a, b in (('C', 'R'), ('K', 'R'), ('CK', 'C'), ('CK', 'R'), ('CKSL', 'CK'))
                                   for c in CASES if a + '_' + c in levels and b + '_' + c in levels])
rows = []
for run in ('R', 'C', 'K', 'CK', 'CKSL'):
    for c in CASES:
        sq = c.rsplit('_', 1)[0] + '_SQ'
        if not c.endswith('_SQ') and run + '_' + c in levels and run + '_' + sq in levels:
            rows.append(dict(scenario=run, case=c, **diff(run + '_' + c, run + '_' + sq)))
write('Policy_minus_SQ.csv', rows)
REF = dict(K04='R', C='R', K17='R', K='R', K35='R', CK='C', CWE='C', CKWE='CK', CKGn='CK', CKGa='CK', CKXp='CK',
           CKB0='CK', CKEx='CK', CKSL='CK', KQ5='K', KVT='K', KQ5VT='KQ5')
for s in SHOCKS:
    REF['C' + s], REF['CK' + s] = 'C', 'CK'
rows, inter = [], []
for c in REPS:
    for v, ref in REF.items():
        a, b = v + '_' + c, ref + '_' + c
        if a in levels and b in levels:
            rows.append(dict(case=c, variant=v, reference=ref, **diff(a, b)))
    terms = {'switches_x_price_coefficient': [('CK', 1), ('K', -1), ('C', -1), ('R', 1)],
             'wage_expectation_x_price_coefficient': [('CKWE', 1), ('CK', -1), ('CWE', -1), ('C', 1)]}
    for s in SHOCKS:
        terms['price_coefficient_x_shock_' + s] = [('CK' + s, 1), ('CK', -1), ('C' + s, -1), ('C', 1)]
    for name, parts in terms.items():
        if all(p + '_' + c in levels for p, _ in parts):
            inter.append(dict(case=c, term=name, **{k: sum(s * levels[p + '_' + c][k] for p, s in parts)
                                                   for k in levels['R_' + c]}))
write('Variant_minus_Reference.csv', rows)
write('Interaction.csv', inter)
PROOF = dict(VT='consumption_price', CS='price_core', WG='nominal_household_disposable', DM='nominal_household_disposable',
             TF='capacity')
rows, proof = [], []
for c in ('DF_M05_SQ', 'DF_ZERO_N3'):
    for s in SHOCKS:
        for run in ('C', 'CK'):
            a, b = run + s + '_' + c, run + '_' + c
            if a not in data:
                continue
            for y in range(2027, 2056):
                rows.append(dict(case=c, shock=s, rule=run, year=y, **{k: data[a][y][k] - data[b][y][k] for k in data[a][y]}))
            key = PROOF[s]
            proof.append(dict(case=c, shock=s, rule=run, entry_point=key,
                              before_2029=max(abs(data[a][y][key] - data[b][y][key]) for y in (2027, 2028, 2029)),
                              base_2030=data[b][2030][key], shocked_2030=data[a][2030][key],
                              change_2030_percent=100 * (data[a][2030][key] / data[b][2030][key] - 1)))
for c in ('DF_M05_SQ', 'DF_ZERO_N3'):
    for run, a, b in (('K', 'KVT_' + c, 'K_' + c), ('KQ5', 'KQ5VT_' + c, 'KQ5_' + c)):
        for y in range(2027, 2056):
            rows.append(dict(case=c, shock='VT', rule=run, year=y, **{k: data[a][y][k] - data[b][y][k] for k in data[a][y]}))
        proof.append(dict(case=c, shock='VT', rule=run, entry_point='consumption_price',
                          before_2029=max(abs(data[a][y]['consumption_price'] - data[b][y]['consumption_price']) for y in (2027, 2028, 2029)),
                          base_2030=data[b][2030]['consumption_price'], shocked_2030=data[a][2030]['consumption_price'],
                          change_2030_percent=100 * (data[a][2030]['consumption_price'] / data[b][2030]['consumption_price'] - 1)))
write('Shock_Deviation_Annual.csv', rows)
write('Shock_Reached.csv', proof)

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

sys.path.insert(0, str(HERE))
import price_identity as PI  # noqa: E402

KAPPA = dict(R=.08, C=.08, K=.26, CK=.26, CKSL=.26, K04=.04, K17=.17, K35=.35, CWE=.08, CKWE=.26, CKGn=.26, CKGa=.26,
             CKXp=.26, CKB0=.26, CKEx=.26, KQ5=.26)
rows = []
for tag, d in sorted(dirs.items()):
    label = tag.split('_')[0]
    shock = next((s for s in SHOCKS if label in ('C' + s, 'CK' + s)), None)
    kappa = KAPPA[label] if label in KAPPA else KAPPA[label[:-2]]
    if label.endswith('WE'):
        continue   # the wage switch does not enter the price equation; covered below with the same coefficient
    worst, year = PI.residual(d, kappa, .26 if label == 'CKSL' else None,
                              shock_years=(2030, 2031) if shock == 'CS' else ())
    rows.append(dict(run=tag, kappa=kappa, max_abs_residual=worst, worst_year=year or '',
                     result='PASS' if worst <= 1e-9 else 'DIFFERS'))
for c in REPS:
    for label in ('CWE', 'CKWE'):
        worst, year = PI.residual(dirs[label + '_' + c], KAPPA[label], None)
        rows.append(dict(run=label + '_' + c, kappa=KAPPA[label], max_abs_residual=worst, worst_year=year or '',
                         result='PASS' if worst <= 1e-9 else 'DIFFERS'))
write('Price_Identity.csv', rows)
print('price identity', sum(r['result'] == 'PASS' for r in rows), '/', len(rows), [r for r in rows if r['result'] != 'PASS'][:8])
