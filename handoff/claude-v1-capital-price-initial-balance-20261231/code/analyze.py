"""Annual tables, price decomposition, initial bridge, responses, supply decomposition and self-checks -> out/*.csv"""
import math
from pathlib import Path
import numpy as np, pandas as pd

H = Path('/home/claude/h11'); OUT = H / 'out'; R = H / 'st3/runs'
P0 = Path('/home/claude/h10/st/runs')
V1 = pd.read_csv('/home/claude/h5/src/chatgpt-v1-real-financial-growth-integration-20261230/Annual.csv')
POLICIES = ('SQ', 'F', 'N3')


def rd(d, n):
    return pd.read_csv(d / (n + '.csv')).set_index('year')


def ok(d):
    return (d / 'External_Finance_Annual.csv').exists() and (d / 'Volume_Measure_Annual.csv').exists()


def col(k, n, fill=0.0):
    return k[n].fillna(fill) if n in k else pd.Series(fill, index=k.index)


def from_run(d):
    k = rd(d, 'Kernel_ON_Annual'); v = rd(d, 'Volume_Measure_Annual'); c = rd(d, 'Credit_Annual'); e = rd(d, 'External_Finance_Annual')
    k = k.loc[2027:]; P = k.defl
    unexec = col(k, 'STRUCT_gov_unexecuted'); m = col(k, 'capital_import_share')
    quote = rd(d, 'Investment_Price_Annual').investment_price.loc[2027:]
    o = pd.DataFrame({
        'nominal_gdp': k.gdp_nominal, 'real_gdp': v.real_gdp_constant_price.loc[2027:],
        'household_income': k.HH_disposable, 'household_income_real': k.HH_disposable / P,
        'consumption_real': k.HH_consumption / P, 'market_consumption_real': v.market_volume_constant_price.loc[2027:],
        'saving_rate_pct': 100 * k.HH_saving / k.HH_disposable,
        'price_level': P, 'inflation_pct': 100 * (P / P.shift() - 1),
        'capital_price_over_price': quote / P,
        'firm_investment_nominal': k.I_firm,
        'firm_investment_real': k.capital_firm_real,
        'firm_investment_at_gdp_price': k.I_firm / P,
        'capital_close': k.capital_close, 'depreciation_real': k.depreciation_real,
        'depreciation_nominal': k.cfc_model_nominal,
        'capacity': k.capacity, 'utilization_pct': 100 * k.real_volume / k.capacity, 'realised_real': k.real_volume,
        'desired_real': k.desired_volume, 'desired_over_capacity': k.desired_volume / k.capacity,
        'desired_over_capacity_executed_orders': (k.desired_volume - (1 - m) * unexec / P) / k.capacity,
        'gov_orders': (k.G_cash + k.G_noncash_cfc + k.I_gg) / P, 'gov_investment': k.I_gg / P,
        'gov_formation_real': col(k, 'capital_government_real'), 'housing_formation_real': col(k, 'capital_housing_real'),
        'exports_real': k.X / P, 'export_orders': col(k, 'EX_real_orders'), 'imports_real': k.M / P,
        'import_share': m,
        'export_claim': e.closing_export_claim.loc[2027:],
        'export_claim_over_gdp_pct': 100 * e.closing_export_claim.loc[2027:] / k.gdp_nominal,
        'export_new_unpaid': e.export_new_unpaid.loc[2027:],
        'borrow_executed': c.executed_nfc.loc[2027:], 'nfc_operating_cash': c.signed_operating_cash.loc[2027:],
        'screening_reason': c.bank_nfc_screen_reason.loc[2027:], 'nfc_arrears': c.arrears_nfc_close.loc[2027:],
        'government_unpaid': k.AP_GOV, 'government_debt_ratio_pct': 100 * k.gg_debt / k.gdp_nominal,
        'fx_index': col(k, 'EG_fx_index', 1.0),
    })
    return o


def from_old(case, ext):
    g = V1[V1.case.isin([case, ext])].drop_duplicates('year').sort_values('year').set_index('year')
    g = g.rename(columns={'real_market_hh_consumption': 'market_consumption_real', 'real_firm_formation': 'firm_investment_real',
                          'real_capital_close': 'capital_close', 'real_capacity': 'capacity',
                          'nfc_credit_execution': 'borrow_executed', 'export_claim_close': 'export_claim'})
    g['utilization_pct'] = 100 * g.utilization; g['desired_real'] = g.real_desired
    g['desired_over_capacity'] = g.real_desired / g.capacity
    return g.loc[2027:]


def from_work(p, case):
    w = pd.read_csv(H / f'work/Annual_{p}.csv'); w = w[w.case == case].set_index('year')
    assert len(w), (p, case)
    w['household_income_real'] = w.household_income / w.price_level
    w['market_consumption_real'] = w.market_consumption; w['gov_orders'] = w.government_orders
    w['firm_investment_real'] = w.firm_investment
    return w


def run_name(tag, p):
    """Fixed F-case runs carry the suffix 2 (redemption ordering fix)."""
    if p == 'F' and tag in ('P', 'I', 'PI'):
        return f'X_{tag}_F2'
    return f'X_{tag}_{p}'


VERSIONS = []   # (version, policy, DataFrame)
missing = []


def add(v, p, d):
    if ok(d):
        VERSIONS.append((v, p, from_run(d)))
    else:
        missing.append(d.name)


for p in POLICIES:
    VERSIONS.append(('V1', p, from_old(f'V1_{p}', f'V1EXT_{p}')))
    VERSIONS.append(('WORK_CAL', p, from_work(p, f'INTEGRATED_{p}')))
    add('PRIOR', p, P0 / f'X_A_{p}')
    add('PRIOR_EXT', p, P0 / f'X_GX_{p}')
    for tag, v in (('P', 'PRICE'), ('I', 'INITIAL'), ('PI', 'BOTH')):
        add(v, p, R / run_name(tag, p))
    add('BOTH_EXT', p, R / f'X_PI_GX_{p}')
    add('BOTH_H30', p, R / f'X_H30_{p}')
for tag, p, v in (('IA_SQ', 'SQ', 'INITIAL_APC_ONLY'), ('IM_SQ', 'SQ', 'INITIAL_IMPORT_ONLY'),
                  ('PIZ_SQ', 'SQ', 'BOTH_REL0'), ('PIN_SQ', 'SQ', 'BOTH_NOIMPORTPRICE'),
                  ('PI_X1_SQ', 'SQ', 'BOTH_EXPORTDEMAND'), ('PI_G0_SQ', 'SQ', 'BOTH_PUBCAP'),
                  ('PI_BOP_SQ', 'SQ', 'BOTH_BOPFX'), ('PI_BOP_N3', 'N3', 'BOTH_BOPFX'),
                  ('WK_SQ', 'SQ', 'BOTH_WORKCOEF'), ('PI_GX_N3_30', 'N3', 'BOTH_EXT_30Y')):
    add(v, p, R / f'X_{tag}')
print('missing', missing)
KEYS = list(from_run(P0 / 'X_A_SQ').columns)
data = pd.concat([g.reset_index().assign(version=v, policy=p) for v, p, g in VERSIONS])
data = data.reindex(columns=['version', 'policy', 'year'] + KEYS)
data.to_csv(OUT / 'Annual.csv', index=False, float_format='%.6f')

NUM = [c for c in KEYS if c != 'screening_reason']
rows = []
for (v, p), g in data.groupby(['version', 'policy']):
    g = g.set_index('year')[NUM].apply(pd.to_numeric, errors='coerce')
    for y in (2027, 2035, 2056, 2075):
        if y in g.index:
            rows.append(dict(version=v, policy=p, year=y, **g.loc[y].to_dict()))
pd.DataFrame(rows).to_csv(OUT / 'Summary.csv', index=False, float_format='%.4f')

# ---- price decomposition ---------------------------------------------------------------------------------------------------------
dec = []
for tag, v in (('X_A_SQ', 'PRIOR'), ('X_P_SQ', 'PRICE'), ('X_PI_SQ', 'BOTH'), ('X_PIZ_SQ', 'BOTH_REL0'), ('X_PIN_SQ', 'BOTH_NOIMPORTPRICE'),
               ('X_PI_F2', 'BOTH_F'), ('X_PI_N3', 'BOTH_N3')):
    d = P0 / tag if v == 'PRIOR' else R / tag
    k = rd(d, 'Kernel_ON_Annual').loc[2027:]
    quote = rd(d, 'Investment_Price_Annual').investment_price.loc[2027:]
    base = 600.0 / 580.0
    t = pd.DataFrame(dict(gdp_price=k.defl, capital_price=quote, capital_price_over_gdp_price=quote / k.defl,
                          consumption_price_index=rd(d, 'Volume_Measure_Annual').market_price_index.loc[2027:],
                          world_price_ref=base * 1.02 ** (k.index - 2026),
                          sna_trend_price_no_shock=base * ((115.1 / 97.4) ** .1) ** (k.index - 2026),
                          fx_index=col(k, 'EG_fx_index', 1.0)), index=k.index)
    for c in ('CAP_domestic_price', 'CAP_import_price', 'CAP_import_weight', 'CAP_common_price', 'CAP_relative_drift', 'CAP_price'):
        t[c] = k[c] if c in k else np.nan
    t['firm_investment_nominal'] = k.I_firm; t['firm_investment_capital_price'] = k.capital_firm_real
    t['firm_investment_gdp_price'] = k.I_firm / k.defl
    t['depreciation_real'] = k.depreciation_real; t['depreciation_nominal'] = k.cfc_model_nominal
    t['capital_open'] = k.capital_open; t['capital_close'] = k.capital_close
    t['capital_replacement_value_nominal'] = k.capital_close * quote
    dec.append(t.reset_index().rename(columns={'index': 'year'}).assign(version=v))
pd.concat(dec).to_csv(OUT / 'Price_Decomposition.csv', index=False, float_format='%.6f')


# ---- initial demand / capacity bridge (2027, real) -------------------------------------------------------------------------------
def decomp(d, y):
    k = rd(d, 'Kernel_ON_Annual'); r = k.loc[y]; P = r.defl
    z = lambda n: float(r[n]) if n in r and r[n] == r[n] else 0.0
    parts = dict(household_market=(r.HH_market_consumption + z('RAT_unrealised_C_hh')) / P, owner_rent=r.owner_service / P,
                 npish=r.C_npish / P, government_current=(r.G_cash + r.G_noncash_cfc) / P, government_investment=r.I_gg / P,
                 firm_investment=(r.I_firm + z('RAT_unrealised_I_firm')) / P, housing=(r.HH_housing_inv + z('RAT_unrealised_I_hh')) / P,
                 npish_investment=r.I_npish / P, exports=(r.X + z('RAT_unrealised_X')) / P)
    imports = -(r.M + r.capital_import_share * (z('RAT_unrealised_C_hh') + z('RAT_unrealised_I_hh') + z('RAT_unrealised_I_firm')
                                               + z('RAT_unrealised_X'))) / P
    parts['imports'] = imports
    parts['wedge_and_other'] = r.desired_volume - sum(parts.values())
    parts.update(desired_total=r.desired_volume, capacity=r.capacity, desired_over_capacity=r.desired_volume / r.capacity)
    return parts


GDP = 642.4147; rent = 0.09100461119585215 * GDP
sna = dict(household_market=329.0041 - rent, owner_rent=rent, npish=11.3596, government_current=129.1003, government_investment=24.5426,
           firm_investment=121.5437 + 5.6168, housing=24.3394, npish_investment=2.7254, exports=141.651, imports=-147.4482)
sna['wedge_and_other'] = GDP - sum(sna.values())
sna = {k: v / GDP * 580 for k, v in sna.items()}
sna.update(desired_total=580.0, capacity=580.0, desired_over_capacity=1.0)
P2 = rd(P0 / 'X_A_SQ', 'Kernel_ON_Annual').loc[2026]; d26 = P2.defl
anchor = dict(household_total_fixed=P2.HH_consumption / d26, npish=P2.C_npish / d26,
              unidentified_fixed=240.0 / d26, desired_total=580.0, capacity=580.0, desired_over_capacity=1.0)
bridge = [dict(column='2026_MODEL_FIXED', **anchor), dict(column='SNA_FY2024_SHARES_x580', **sna)]
for name, d in (('2027_PRIOR', P0 / 'X_A_SQ'), ('2027_APC_ONLY', R / 'X_IA_SQ'), ('2027_IMPORT_ONLY', R / 'X_IM_SQ'),
                ('2027_INITIAL', R / 'X_I_SQ'), ('2027_PRICE', R / 'X_P_SQ'), ('2027_BOTH', R / 'X_PI_SQ'),
                ('2027_NOSHOCK_PRIOR', P0 / 'X_D_NEITHER'), ('2027_NOSHOCK_INITIAL', R / 'X_DN_I'), ('2027_NOSHOCK_BOTH', R / 'X_DN_PI')):
    bridge.append(dict(column=name, **decomp(d, 2027)))
pd.DataFrame(bridge).set_index('column').T.to_csv(OUT / 'Initial_Bridge.csv', index_label='item', float_format='%.4f')
later = []
for name, d in (('PRIOR', P0 / 'X_A_SQ'), ('BOTH', R / 'X_PI_SQ')):
    for y in (2027, 2035, 2056, 2075):
        later.append(dict(version=name, year=y, **decomp(d, y)))
pd.DataFrame(later).to_csv(OUT / 'Demand_Decomposition.csv', index=False, float_format='%.4f')

# ---- policy responses: +1 trillion yen ordered in 2035, t = 0, 1, 5, 10 ---------------------------------------------------------
RC = ['real_gdp', 'consumption_real', 'firm_investment_real', 'gov_orders', 'imports_real', 'exports_real', 'capital_close', 'capacity',
      'desired_over_capacity', 'price_level', 'household_income_real', 'borrow_executed']
YEARS = [2035, 2036, 2040, 2045]
resp = []
TRIPLES = []
for p in ('SQ', 'F', 'N3'):
    base_t = R / dict(SQ='X_BASE46_SQ', F='X_PI_F2', N3='X_PI_N3')[p]
    TRIPLES += [('BOTH', 'tight', p, 'ORDER', base_t, R / f'X_RO_{p}'), ('BOTH', 'tight', p, 'INCOME', base_t, R / f'X_RI_{p}'),
                ('BOTH', 'slack', p, 'ORDER', R / f'X_SL_{p}', R / f'X_SL_RO_{p}'),
                ('BOTH', 'slack', p, 'INCOME', R / f'X_SL_{p}', R / f'X_SL_RI_{p}')]
TRIPLES += [('PRIOR', 'tight', 'SQ', 'ORDER', P0 / 'X_A_SQ', P0 / 'X_RO_A_SQ'), ('PRIOR', 'tight', 'SQ', 'INCOME', P0 / 'X_A_SQ', P0 / 'X_RI_A_SQ'),
            ('PRIOR', 'slack', 'SQ', 'ORDER', P0 / 'X_SL_A', P0 / 'X_SL_A_RO'), ('PRIOR', 'slack', 'SQ', 'INCOME', P0 / 'X_SL_A', P0 / 'X_SL_A_RI')]
for v, cond, p, shock, b, s in TRIPLES:
    if not (ok(b) and ok(s)):
        print('missing response', v, cond, p, shock); continue
    fb = from_run(b); fs = from_run(s)
    x = fs.loc[YEARS, RC] - fb.loc[YEARS, RC]
    resp.append(x.reset_index().assign(version=v, condition=cond, policy=p, shock=shock, t=[0, 1, 5, 10],
                                       base_desired_over_capacity=fb.loc[YEARS, 'desired_over_capacity'].values))
pd.concat(resp).to_csv(OUT / 'Response.csv', index=False, float_format='%.6f')

# ---- supply side -----------------------------------------------------------------------------------------------------------------
sup = []
for v, p, tag in [('PRIOR', p, None) for p in POLICIES] + [(vv, p, t) for p in POLICIES for t, vv in (('P', 'PRICE'), ('I', 'INITIAL'), ('PI', 'BOTH'))]:
    d = P0 / f'X_A_{p}' if tag is None else R / run_name(tag, p)
    k = rd(d, 'Kernel_ON_Annual')
    for y in (2035, 2056, 2075):
        a, b = k.loc[2027], k.loc[y]
        r = dict(version=v, policy=p, to=y, total=math.log(b.capacity / a.capacity),
                 labour=.65 * math.log(b.capacity_labor_index / a.capacity_labor_index),
                 technology=math.log(b.capacity_technology / a.capacity_technology),
                 capital=.35 * math.log(b.capital_open / a.capital_open),
                 disruption=math.log(b.capacity_disruption / a.capacity_disruption))
        r['residual'] = r['total'] - r['labour'] - r['technology'] - r['capital'] - r['disruption']
        sup.append(r)
pd.DataFrame(sup).to_csv(OUT / 'Supply_Decomposition.csv', index=False, float_format='%.6f')

# ---- self-checks (not independent verification) ----------------------------------------------------------------------------------
checks = []


def chk(run, name, value, tol):
    checks.append(dict(run=run, check=name, max_abs=float(value), tolerance=tol, result='PASS' if value <= tol else 'FAIL'))


for d in sorted(R.glob('X_*')):
    if d.name.startswith('X_DBG'):
        continue
    if not ok(d):
        checks.append(dict(run=d.name, check='completed', max_abs=np.nan, tolerance=0, result='NOT_COMPLETED')); continue
    k = rd(d, 'Kernel_ON_Annual').loc[2027:]
    m = col(k, 'capital_import_share'); un = col(k, 'STRUCT_gov_unexecuted') / k.defl
    chk(d.name, 'volume_identity', (k.real_volume - np.minimum(k.capacity, k.desired_volume - (1 - m) * un)).abs().max(), 1e-6)
    chk(d.name, 'capital_carry', (k.capital_open - k.capital_close.shift()).abs().max(), 1e-6)
    parts = sum(col(k, c) for c in ('capital_housing_real', 'capital_firm_real', 'capital_government_real', 'capital_npish_real'))
    chk(d.name, 'formation_components', (parts - k.capital_formation_gross_real).abs().max(), 1e-6)
    if 'CAP_price' in k and k.CAP_price.notna().any():
        q = rd(d, 'Investment_Price_Annual').investment_price.loc[2027:]
        w = k.CAP_import_weight; drift = k.CAP_relative_drift
        chk(d.name, 'capital_price_recompute', (k.CAP_price - np.exp((1 - w) * np.log(k.defl) + w * np.log(k.CAP_import_price)) * drift).abs().max(), 1e-9)
        chk(d.name, 'capital_price_applied_to_formation', (q - k.CAP_price).abs().max(), 1e-9)
        # accepted volume can only fall short of nominal orders / price (unfilled invoices)
        chk(d.name, 'firm_formation_not_above_nominal', (k.capital_firm_real - k.I_firm / q).max(), 1e-8)
    e = rd(d, 'External_Finance_Annual').loc[2027:]
    j = pd.read_csv(d / 'External_Finance_Journal.csv')
    conv = j.groupby('year')['converted_to_bond_or_settled'].sum().reindex(e.index).fillna(0.) if 'converted_to_bond_or_settled' in j else 0.
    chk(d.name, 'export_claim_rollforward', (e.closing_export_claim - (e.opening_export_claim + e.export_new_unpaid - e.export_old_recovery - conv)).abs().max(), 1e-6)


def same(a, b, name, upto=None):
    if not (ok(a) and ok(b)):
        checks.append(dict(run=a.name, check=name, max_abs=np.nan, tolerance=0, result='NOT_COMPLETED')); return
    x = rd(a, 'Kernel_ON_Annual'); y = rd(b, 'Kernel_ON_Annual')
    if upto:
        x, y = x.loc[:upto], y.loc[:upto]
    y = y.loc[x.index.intersection(y.index)]; x = x.loc[y.index]
    cols = [c for c in x.columns if c in y.columns and pd.api.types.is_numeric_dtype(x[c]) and x[c].dtype != bool]
    texts = [c for c in x.columns if c in y.columns and c not in cols and not x[c].fillna('').astype(str).equals(y[c].fillna('').astype(str))]
    chk(a.name, name + '_text', len(texts), 0)
    chk(a.name, name, float(np.nanmax((x[cols] - y[cols]).abs().values)), 1e-6)


same(R / 'X_T_OFF_GX_SQ', P0 / 'X_A_SQ', 'switches_off_equals_prior_2026_2030')
same(R / 'X_A_F2', P0 / 'X_A_F', 'redemption_fix_neutral_in_prior_F')
for p in POLICIES:
    same(R / f'X_H30_{p}', R / run_name('PI', p), 'period_independence_2027_2056', 2056)
pd.DataFrame(checks).to_csv(OUT / 'Checks.csv', index=False, float_format='%.3e')
c = pd.DataFrame(checks); print(c.groupby(['check', 'result']).size().to_string())
