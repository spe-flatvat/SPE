"""Annual tables, demand decomposition, responses, supply decomposition and self-checks.  -> out/*.csv"""
import math
from pathlib import Path
import numpy as np, pandas as pd

H = Path('/home/claude/h10'); OUT = H / 'out'; R = H / 'st/runs'
R2 = H / 'st2/runs'; H8 = Path('/home/claude/h8'); H5 = Path('/home/claude/h5')
V1 = pd.read_csv(H5 / 'src/chatgpt-v1-real-financial-growth-integration-20261230/Annual.csv')


def rd(d, n):
    return pd.read_csv(d / (n + '.csv')).set_index('year')


def ok(d):
    return (d / 'External_Finance_Annual.csv').exists() and (d / 'Volume_Measure_Annual.csv').exists()


def col(k, n, fill=0.0):
    return k[n].fillna(fill) if n in k else pd.Series(fill, index=k.index)


def from_run(d):
    k = rd(d, 'Kernel_ON_Annual'); v = rd(d, 'Volume_Measure_Annual'); c = rd(d, 'Credit_Annual'); e = rd(d, 'External_Finance_Annual')
    P = k.defl
    unexec = col(k, 'STRUCT_gov_unexecuted'); m = col(k, 'capital_import_share')
    sh = k.F_fin_repl + k.F_fin_exp
    o = pd.DataFrame({
        'nominal_gdp': k.gdp_nominal, 'real_gdp': v.real_gdp_constant_price,
        'household_income': k.HH_disposable, 'household_income_real': k.HH_disposable / P,
        'market_consumption': v.market_volume_constant_price, 'saving_real': k.HH_saving / P,
        'saving_rate_pct': 100 * k.HH_saving / k.HH_disposable,
        'wage_bill': k.wage_bill, 'real_wage_per_labour': k.wage_bill / P / k.b10_labor_index,
        'price_level': P, 'inflation_pct': 100 * (P / P.shift() - 1),
        'firm_investment': k.capital_firm_real, 'invest_intended': (k.F_repl_wanted + k.F_exp_wanted) / P,
        'invest_funded': sh / P, 'borrow_executed': c.executed_nfc, 'nfc_arrears': c.arrears_nfc_close,
        'capital_close': k.capital_close, 'capacity': k.capacity, 'utilization_pct': 100 * k.real_volume / k.capacity,
        'realised_real': k.real_volume,
        'desired_real': k.desired_volume - (1 - m) * unexec / P,
        'desired_over_capacity': (k.desired_volume - (1 - m) * unexec / P) / k.capacity,
        'gov_orders': (k.G_cash + k.G_noncash_cfc + k.I_gg) / P,
        'gov_unexecuted': unexec / P,
        'gov_payroll': k.gov_compensation / P, 'gov_supplies': k.gov_intermediate / P,
        'gov_inkind_medical_care': (k.G_cash - k.gov_compensation - k.gov_intermediate) / P,
        'gov_investment': k.I_gg / P, 'gov_cfc': k.G_noncash_cfc / P,
        'government_unpaid': k.AP_GOV, 'government_debt_ratio_pct': 100 * k.gg_debt / k.gdp_nominal,
        'housing_formation': col(k, 'capital_housing_real'), 'npish_formation': col(k, 'capital_npish_real'),
        'gov_formation': col(k, 'capital_government_real'),
        'export_orders': col(k, 'EX_real_orders'), 'exports_real': k.X / P,
        'export_unfilled': col(k, 'EX_real_orders') - k.X / P,
        'imports_real': k.M / P, 'export_claim': e.closing_export_claim,
        'export_new_unpaid': e.export_new_unpaid,
        'world_index': col(k, 'EG_world_index', np.nan), 'fx_index': col(k, 'EG_fx_index', 1.0),
        'public_capital': col(k, 'EG_public_capital_open', np.nan),
        'public_invest_desired': col(k, 'EG_public_invest_desired_real', np.nan),
    })
    return o.loc[2027:]


RUNS = {'PRIOR': str(H8 / 'st/runs/X_G_{p}'), 'PRIOR_PWR': str(R / 'X_P_{p}'), 'GOV': str(R / 'X_G_{p}'),
        'EXT': str(R / 'X_X_{p}'), 'NEW': str(R / 'X_GX_{p}'), 'NEW_PWR': str(R / 'X_GXP_{p}'),
        'BOP2': str(R2 / 'X_B2_{p}'), 'BOP5': str(R2 / 'X_B5_{p}'),
        'WCOEF': str(R / 'X_AW_{p}'), 'NEW_WCOEF': str(R / 'X_GXW_{p}')}
KEYS = list(from_run(Path(RUNS['PRIOR'].format(p='SQ'))).columns)


def from_old(case, ext):
    g = V1[V1.case.isin([case, ext])].drop_duplicates('year').sort_values('year').set_index('year')
    g = g.rename(columns={'real_market_hh_consumption': 'market_consumption', 'real_firm_formation': 'firm_investment',
                          'real_capital_close': 'capital_close', 'real_capacity': 'capacity',
                          'nfc_credit_execution': 'borrow_executed', 'export_claim_close': 'export_claim'})
    g['utilization_pct'] = 100 * g.utilization; g['desired_real'] = g.real_desired
    g['desired_over_capacity'] = g.real_desired / g.capacity
    return g.loc[2027:]


def from_work(p, case):
    w = pd.read_csv(H / f'work_cal/Annual_{p}.csv'); w = w[w.case == case].set_index('year')
    w['household_income_real'] = w.household_income / w.price_level
    w['gov_orders'] = w.government_orders; w['export_claim'] = w.export_claim
    return w


data = []
missing = []
for p in ('SQ', 'F', 'N3'):
    data.append(from_old(f'V1_{p}', f'V1EXT_{p}').reset_index().assign(version='V1', policy=p))
    data.append(from_work(p, f'NEW50_{p}').reset_index().assign(version='WORK_PREV', policy=p))
    data.append(from_work(p, 'INTEGRATED30_SQ' if p == 'SQ' else f'INTEGRATED_{p}').reset_index().assign(version='WORK_CAL', policy=p))
    for n, path in RUNS.items():
        d = Path(path.format(p=p))
        if ok(d):
            data.append(from_run(d).reset_index().assign(version=n, policy=p))
        elif not (n in ('WCOEF', 'NEW_WCOEF') and p == 'F'):
            missing.append(f'{n}_{p}')
for tag, p in [(t, 'SQ') for t in ('S_X0', 'S_X2', 'S_X1NF', 'S_G5', 'S_ETA', 'S_FX1', 'H30_SQ')] + \
        [('S_X1NF_F', 'F'), ('S_X1NF_N3', 'N3'), ('H30_F', 'F'), ('H30_N3', 'N3'),
         ('D_NORISK', 'SQ'), ('D_NOAC', 'SQ'), ('D_NEITHER', 'SQ')]:
    d = R / f'X_{tag}'
    name = tag[:-len(p) - 1] if tag.endswith('_' + p) else tag
    if ok(d):
        data.append(from_run(d).reset_index().assign(version=name, policy=p))
    else:
        missing.append(tag)
for tag, p, name in (('R_X0_SQ', 'SQ', 'S_X0_PARTIAL'), ('R_GXW_N3', 'N3', 'NEW_WCOEF_PARTIAL')):
    d = R2 / f'X_{tag}'
    if ok(d):
        data.append(from_run(d).reset_index().assign(version=name, policy=p))
for tag, p, name in (('M_A_N3', 'N3', 'LINK_PRIOR'), ('M_GX_N3', 'N3', 'LINK_NEW'), ('M_GX_SQ', 'SQ', 'LINK_NEW')):
    d = R2 / f'X_{tag}'
    if ok(d):
        data.append(from_run(d).reset_index().assign(version=name, policy=p))
data = pd.concat(data).reindex(columns=['version', 'policy', 'year'] + KEYS)
data.to_csv(OUT / 'Annual.csv', index=False, float_format='%.6f')
print('missing', missing)

rows = []
for (v, p), g in data.groupby(['version', 'policy']):
    g = g.set_index('year')[KEYS].apply(pd.to_numeric, errors='coerce')
    for y in (2027, 2035, 2056, 2075):
        if y in g.index:
            rows.append(dict(version=v, policy=p, period=str(y), **g.loc[y].to_dict()))
    if g.index.max() == 2075:
        rows.append(dict(version=v, policy=p, period='cum2027_2075', **g.sum(min_count=1).to_dict()))
pd.DataFrame(rows).to_csv(OUT / 'Summary.csv', index=False, float_format='%.4f')

# responses to +1 trillion yen ordered in 2035 (t = 0, 1, 5, 10)
RC = ['real_gdp', 'market_consumption', 'invest_intended', 'firm_investment', 'capital_close', 'capacity',
      'desired_over_capacity', 'imports_real', 'exports_real', 'export_orders', 'gov_orders', 'gov_investment',
      'price_level', 'household_income_real', 'saving_real', 'borrow_executed', 'gov_unexecuted']
resp = []
for p, pairs in (('SQ', ('A', 'GX', 'SL_A', 'SL_GX')), ('F', ('A', 'GX')), ('N3', ('A', 'GX'))):
    for s in pairs:
        base = R / (f'X_{s}' if s.startswith('SL_') else f'X_{s}_{p}')
        for shock, tag in (('ORDER', 'RO'), ('INCOME', 'RI')):
            run = R / (f'X_{s}_{tag}' if s.startswith('SL_') else f'X_{tag}_{s}_{p}')
            if not (ok(base) and ok(run)):
                print('missing response', s, shock, p); continue
            x = (from_run(run)[RC] - from_run(base)[RC]).loc[[2035, 2036, 2040, 2045]]
            b = from_run(base).loc[[2035, 2036, 2040, 2045]]
            resp.append(x.reset_index().assign(set=s, shock=shock, policy=p, base_desired_over_capacity=b.desired_over_capacity.values))
pd.concat(resp).to_csv(OUT / 'Response_Annual.csv', index=False, float_format='%.6f')

# initial condition: demand and capacity in the first years with shocks switched off
ic = []
for n, d in (('BASE', R / 'X_A_SQ'), ('NORISK', R / 'X_D_NORISK'), ('NOAC', R / 'X_D_NOAC'), ('NEITHER', R / 'X_D_NEITHER'),
             ('NEW', R / 'X_GX_SQ')):
    if ok(d):
        g = from_run(d).loc[[2027, 2028, 2030, 2035], ['capacity', 'desired_real', 'desired_over_capacity', 'gov_orders',
                                                       'market_consumption', 'firm_investment', 'exports_real', 'imports_real', 'price_level']]
        ic.append(g.reset_index().assign(case=n))
pd.concat(ic).to_csv(OUT / 'Initial_Condition.csv', index=False, float_format='%.6f')

# supply side: log change of capacity components
sup = []
for n, path in RUNS.items():
    for p in ('SQ', 'F', 'N3'):
        d = Path(path.format(p=p))
        if not ok(d):
            continue
        k = rd(d, 'Kernel_ON_Annual')
        for y in (2056, 2075):
            a, b = k.loc[2027], k.loc[y]
            r = dict(version=n, policy=p, to=y, total=math.log(b.capacity / a.capacity),
                     labour=.65 * math.log(b.capacity_labor_index / a.capacity_labor_index),
                     technology=math.log(b.capacity_technology / a.capacity_technology),
                     capital=.35 * math.log(b.capital_open / a.capital_open),
                     disruption=math.log(b.capacity_disruption / a.capacity_disruption))
            r['residual'] = r['total'] - r['labour'] - r['technology'] - r['capital'] - r['disruption']
            sup.append(r)
pd.DataFrame(sup).to_csv(OUT / 'Supply_Decomposition.csv', index=False, float_format='%.6f')

# self-checks (not independent verification)
W = pd.read_csv(H / 'st/inputs/World_Growth_GS2022.csv').set_index('year').world_growth
X0 = float(pd.read_csv('/home/claude/h3/inputs_ext/Export_Path_M24j_SQ.csv').set_index('year').real_volume[2027])
SHARE = {'X': -.01, 'GX': -.01, 'GXP': -.01, 'GXW': -.01}
checks = []


def add(run, name, value, tol):
    checks.append(dict(run=run, check=name, max_abs=float(value), tolerance=tol, result='PASS' if value <= tol else 'FAIL'))


for d in sorted(R.glob('X_*')) + sorted(R2.glob('X_*')):
    if not ok(d):
        checks.append(dict(run=d.name, check='completed', max_abs=np.nan, tolerance=0, result='NOT_COMPLETED')); continue
    k = rd(d, 'Kernel_ON_Annual').loc[2027:]
    m = col(k, 'capital_import_share'); un = col(k, 'STRUCT_gov_unexecuted') / k.defl
    add(d.name, 'volume_identity', (k.real_volume - np.minimum(k.capacity, k.desired_volume - (1 - m) * un)).abs().max(), 1e-6)
    add(d.name, 'capital_carry', (k.capital_open - k.capital_close.shift()).abs().max(), 1e-6)
    if 'EG_public_capital_open' in k and k.EG_public_capital_open.notna().any():
        K = k.EG_public_capital_open; delta = k.EG_public_dep_real.iloc[0] / K.iloc[0]
        add(d.name, 'public_capital_recursion', (K - (K.shift() * (1 - delta) + k.capital_government_real.shift())).abs().max(), 1e-6)
    if 'EG_world_index' in k and k.EG_world_index.notna().any():
        widx = pd.Series({y: float(np.prod([1 + W[z] for z in range(2028, y + 1)])) for y in k.index})
        add(d.name, 'world_index_recompute', (k.EG_world_index - widx).abs().max(), 1e-9)
    if 'EG_fx_index' in k and k.EG_fx_index.notna().any():
        lam = 1.0 if d.name == 'X_S_FX1' else .5
        psi = .2 if d.name.startswith('X_B2_') else .5 if d.name.startswith('X_B5_') else 0.
        bal = ((k.X - k.M) / k.gdp_nominal).shift() if psi else 0.0 * k.defl
        pi = np.log(k.defl / k.defl.shift())
        chg = np.log(k.EG_fx_index / k.EG_fx_index.shift()).loc[2029:]
        add(d.name, 'fx_recompute', (chg - lam * (pi.shift().loc[2029:] - math.log(1.02)) + psi * bal.loc[2029:]).abs().max(), 1e-8)
    e = rd(d, 'External_Finance_Annual').loc[2027:]
    j = pd.read_csv(d / 'External_Finance_Journal.csv')
    conv = j.groupby('year')['converted_to_bond_or_settled'].sum().reindex(e.index).fillna(0.) if 'converted_to_bond_or_settled' in j else 0.
    add(d.name, 'export_claim_rollforward', (e.closing_export_claim - (e.opening_export_claim + e.export_new_unpaid - e.export_old_recovery - conv)).abs().max(), 1e-6)
def same(a, b, name, upto=None):
    if not (ok(a) and ok(b)):
        checks.append(dict(run=a.name, check=name, max_abs=np.nan, tolerance=0, result='NOT_COMPLETED')); return
    x = rd(a, 'Kernel_ON_Annual'); y = rd(b, 'Kernel_ON_Annual')
    if upto:
        x, y = x.loc[:upto], y.loc[:upto]
    cols = [c for c in x.columns if c in y.columns and pd.api.types.is_numeric_dtype(x[c]) and x[c].dtype != bool]
    texts = [c for c in x.columns if c in y.columns and c not in cols and not x[c].fillna('').astype(str).equals(y[c].fillna('').astype(str))]
    checks.append(dict(run=a.name, check=name + '_text', max_abs=len(texts), tolerance=0, result='PASS' if not texts else 'FAIL'))
    add(a.name, name, float(np.nanmax((x[cols] - y[cols]).abs().values)), 0.0)


for p in ('SQ', 'F', 'N3'):
    same(R / f'X_A_{p}', H8 / f'st/runs/X_G_{p}', 'switches_off_equals_prior')
    same(R / f'X_P_{p}', Path(f'/home/claude/h9/st/runs/X_P_PWR_{p}'), 'switches_off_equals_prior_pwr')
    same(R / f'X_H30_{p}', R / f'X_GX_{p}', 'period_independence_2027_2055', 2055)
same(R2 / 'X_T_OFF2', R / 'X_GX_SQ', 'second_stage_equals_first')
pd.DataFrame(checks).to_csv(OUT / 'Checks.csv', index=False, float_format='%.3e')
c = pd.DataFrame(checks); print(c.groupby(['check', 'result']).size().to_string())
