"""Annual tables, 2026 base accounts, demand/supply decomposition, diagnostics and self-checks -> out/*.csv"""
import io, math
from pathlib import Path
import numpy as np, pandas as pd

H = Path('/home/claude/h12'); OUT = H / 'out'; R = H / 'st4/runs'; P = Path('/home/claude/h11/st3/runs')
DEMO = next((H / 'st4/workspace').rglob('SQ_Annual_Population_Labor_A_Core_GDP_2026_2055.csv'))
POL = ('SQ', 'F', 'N3')
RUNS = {('OFF', 'SQ'): R / 'X_P_SQ', ('OFF', 'F'): P / 'X_PI_F2', ('OFF', 'N3'): P / 'X_PI_N3',
        ('INITIAL', 'SQ'): R / 'X_I_SQ', ('INITIAL', 'F'): R / 'X_I_F2', ('INITIAL', 'N3'): R / 'X_I_N3',
        ('LIMITED', 'SQ'): R / 'X_C_SQ', ('LIMITED', 'F'): R / 'X_C_F2', ('LIMITED', 'N3'): R / 'X_C_N3'}


def rd(d, n):
    return pd.read_csv(d / (n + '.csv')).set_index('year')


def col(k, n, fill=0.0):
    return k[n].fillna(fill) if n in k else pd.Series(fill, index=k.index)


def population():
    d = pd.read_csv(DEMO).set_index('year')
    pop = {y: float(d.loc[y, 'population']) for y in d.index}
    g = {c: (d.loc[2055, c] / d.loc[2045, c]) ** .1 - 1 for c in ('under15', 'working_age', 'elderly')}
    for y in range(2056, 2076):
        pop[y] = sum(d.loc[2055, c] * (1 + g[c]) ** (y - 2055) for c in g)
    return pd.Series(pop)


POP = population()


def annual(d):
    k = rd(d, 'Kernel_ON_Annual'); v = rd(d, 'Volume_Measure_Annual'); c = rd(d, 'Credit_Annual'); e = rd(d, 'External_Finance_Annual')
    quote = rd(d, 'Investment_Price_Annual').investment_price
    Pr = k.defl; Y = k.index
    base = k.index == 2026
    rv = v.real_gdp_constant_price.reindex(Y)
    rv[base] = k.real_gdp[base]
    firm_real = col(k, 'capital_firm_real', np.nan); firm_real[base] = k.I_firm[base] / Pr[base]
    dep = col(k, 'depreciation_real', np.nan)
    formation = col(k, 'capital_formation_gross_real', np.nan); formation[base] = col(k, 'BASE_formation_real', np.nan)[base]
    os_total = col(k, 'os_nfc') + col(k, 'os_fin') + col(k, 'os_hh')
    o = pd.DataFrame({
        'nominal_gdp': k.gdp_nominal, 'real_gdp': rv, 'real_gdp_per_capita_man_yen': rv * 1e12 / POP.reindex(Y) / 1e4,
        'consumption_real': k.HH_consumption / Pr, 'consumption_nominal': k.HH_consumption,
        'disposable_income': k.HH_disposable, 'disposable_income_real': k.HH_disposable / Pr,
        'price_level': Pr, 'capacity': col(k, 'capacity', 580.0).where(~base, 580.0),
        'utilization_pct': 100 * k.real_volume / k.capacity, 'desired_real': k.desired_volume,
        'desired_over_capacity': k.desired_volume / k.capacity,
        'gov_demand_real': (col(k, 'G_cash') + col(k, 'G_noncash_cfc') + col(k, 'I_gg')) / Pr,
        'exports_real': col(k, 'X') / Pr, 'imports_real': col(k, 'M') / Pr,
        'firm_investment_real': firm_real, 'formation_real': formation, 'depreciation_real': dep,
        'capital_close': k.capital_close, 'capital_price_over_price': quote.reindex(Y) / Pr,
        'operating_surplus_net': os_total, 'nfc_surplus_net': col(k, 'os_nfc'),
        'borrow_executed': c.executed_nfc.reindex(Y), 'nfc_operating_cash': c.signed_operating_cash.reindex(Y),
        'screening_reason': c.bank_nfc_screen_reason.reindex(Y), 'nfc_arrears': c.arrears_nfc_close.reindex(Y),
        'export_claim': e.closing_export_claim.reindex(Y),
        'export_claim_over_gdp_pct': 100 * e.closing_export_claim.reindex(Y) / k.gdp_nominal,
        'government_debt_ratio_pct': 100 * col(k, 'gg_debt', np.nan) / k.gdp_nominal,
    })
    return o


data = pd.concat([annual(d).reset_index().assign(version=v, policy=p) for (v, p), d in RUNS.items()])
data = data[['version', 'policy', 'year'] + [c for c in data.columns if c not in ('version', 'policy', 'year')]]
data.to_csv(OUT / 'Annual.csv', index=False, float_format='%.6f')

NUM = [c for c in data.columns if c not in ('version', 'policy', 'year', 'screening_reason')]
rows = []
for (v, p), g in data.groupby(['version', 'policy']):
    g = g.set_index('year')
    for name, a, b in (('FY2027-2056', 2027, 2056), ('FY2027-2075', 2027, 2075)):
        s = g.loc[a:b]
        rows.append(dict(version=v, policy=p, period=name, years=len(s), end_year=b,
                         real_gdp_end=s.real_gdp.iloc[-1], real_gdp_sum=s.real_gdp.sum(), consumption_real_sum=s.consumption_real.sum(),
                         capacity_end=s.capacity.iloc[-1], desired_over_capacity_mean=s.desired_over_capacity.mean(),
                         excess_years=int((s.desired_over_capacity > 1.0005).sum()),
                         full_utilization_years=int((s.utilization_pct >= 99.9).sum()),
                         capital_end=s.capital_close.iloc[-1], price_end=s.price_level.iloc[-1],
                         export_claim_pct_end=s.export_claim_over_gdp_pct.iloc[-1]))
pd.DataFrame(rows).to_csv(OUT / 'Summary.csv', index=False, float_format='%.4f')

# ---- 2026 base accounts: FY2024 official shares x 600 against the model row before / after ------------------------------------
G = 642.4147; s = 600.0 / G
off = rd(R / 'X_P_SQ', 'Kernel_ON_Annual').loc[2026]; new = rd(R / 'X_I_SQ', 'Kernel_ON_Annual').loc[2026]
v = lambda r, n: float(r[n]) if n in r and r[n] == r[n] else 0.0
B = [('支出', '家計最終消費（帰属家賃を含む）', 329.0041, 'HH_consumption'), ('支出', '対家計非営利団体消費', 11.3596, 'C_npish'),
     ('支出', '政府最終消費（うち固定資本減耗を除く）', 129.1003 - 22.3064, 'G_cash'), ('支出', '政府の固定資本減耗', 22.3064, 'G_noncash_cfc'),
     ('支出', '住宅投資（家計）', 24.3394, 'HH_housing_inv'), ('支出', '企業設備投資（非金融・金融）', 121.5437 + 5.6168, 'I_firm'),
     ('支出', '公的固定資本形成', 24.5426, 'I_gg'), ('支出', '非営利の固定資本形成', 2.7254, 'I_npish'),
     ('支出', '輸出', 141.651, 'X'), ('支出', '輸入（控除）', 147.4482, 'M'),
     ('支出', '未同定の需要（固定行の残余）', 0.0, 'unid_demand'),
     ('所得', '雇用者報酬', 314.0659, 'comp_total'), ('所得', '営業余剰・混合所得（純）', 98.2263, 'os_total'),
     ('所得', '固定資本減耗', 174.6742, 'cfc_model_nominal'), ('所得', '生産・輸入品に課される税', 56.0819, 'tprod'),
     ('所得', '補助金（控除）', 7.0667, 'subs'),
     ('家計', '可処分所得', 332.5124, 'HH_disposable'), ('家計', '貯蓄', 2.64, 'HH_saving'),
     ('資金過不足', '家計', 12.8812, 'NL_HH'), ('資金過不足', '非金融法人', 13.8562, 'NL_NFC'), ('資金過不足', '金融機関', 5.2201, 'NL_FIN'),
     ('資金過不足', '政府（社会保障を含む）', -8.9119, None), ('資金過不足', '非営利団体', -0.2371, 'NL_NPISH'),
     ('資金過不足', '海外', -29.2417, 'NL_ROW'), ('資金過不足', '未同定部門', 0.0, 'NL_UNID'), ('資金過不足', '決済中継勘定', 0.0, 'NL_CLR')]
rows = []
for group, label, obs, key in B:
    if key is None:
        a, b = v(off, 'NL_GOV') + v(off, 'NL_SS'), v(new, 'NL_GOV') + v(new, 'NL_SS')
    else:
        a, b = v(off, key), v(new, key)
    if key == 'unid_demand':
        b = v(new, 'BASE_statistical_residual')
    rows.append(dict(group=group, item=label, official_scaled=obs * s, model_before=a, model_after=b,
                     gap_before=a - obs * s, gap_after=b - obs * s))
rows.append(dict(group='未同定', item='固定行の需要のうち政府の非社会保障購入（公的請求の形成元）', official_scaled=np.nan,
                 model_before=np.nan, model_after=v(new, 'BASE_government_purchases_non_ss')))
pd.DataFrame(rows).to_csv(OUT / 'Base_2026.csv', index=False, float_format='%.4f')

bs = []
for tag, d in (('before', R / 'X_P_SQ'), ('after', R / 'X_I_SQ')):
    b = pd.read_csv(d / 'Balance_Sheets.csv')
    b = b[(b.year == 2026)]
    bs.append(b.assign(version=tag))
pd.concat(bs).to_csv(OUT / 'Sector_Balance_Sheets_2026.csv', index=False, float_format='%.6f')

# ---- 2026 -> 2027 connection (SQ) ----------------------------------------------------------------------------------------------
items = ['HH_consumption', 'C_npish', 'G_cash', 'G_noncash_cfc', 'HH_housing_inv', 'I_firm', 'I_gg', 'I_npish', 'X', 'M',
         'cfc_model_nominal', 'os_nfc', 'os_fin', 'HH_disposable', 'gdp_nominal', 'real_gdp', 'capacity', 'desired_volume']
rows = []
for tag, d in (('before', R / 'X_P_SQ'), ('after', R / 'X_I_SQ'), ('limited', R / 'X_C_SQ')):
    k = rd(d, 'Kernel_ON_Annual')
    for n in items:
        a = float(k.loc[2026, n]) if n in k and k.loc[2026, n] == k.loc[2026, n] else np.nan
        rows.append(dict(version=tag, item=n, y2026=a, y2027=float(k.loc[2027, n])))
pd.DataFrame(rows).to_csv(OUT / 'Connection_2026_2027.csv', index=False, float_format='%.4f')


# ---- demand decomposition (real, ratio to capacity) -----------------------------------------------------------------------------
def decomp(k, y):
    r = k.loc[y]; Pr = r.defl
    z = lambda n: float(r[n]) if n in r and r[n] == r[n] else 0.0
    parts = dict(household_market=(r.HH_market_consumption + z('RAT_unrealised_C_hh')) / Pr, owner_rent=z('owner_service') / Pr,
                 npish=r.C_npish / Pr, government_current=(r.G_cash + r.G_noncash_cfc) / Pr, government_investment=r.I_gg / Pr,
                 firm_investment=(r.I_firm + z('RAT_unrealised_I_firm')) / Pr, housing=(r.HH_housing_inv + z('RAT_unrealised_I_hh')) / Pr,
                 npish_investment=r.I_npish / Pr, exports=(r.X + z('RAT_unrealised_X')) / Pr)
    parts['imports'] = -(r.M + z('capital_import_share') * (z('RAT_unrealised_C_hh') + z('RAT_unrealised_I_hh')
                                                          + z('RAT_unrealised_I_firm') + z('RAT_unrealised_X'))) / Pr
    parts['wedge_and_other'] = r.desired_volume - sum(parts.values())
    parts['desired_total'] = r.desired_volume
    return parts


rows = []
for (ver, pol), d in RUNS.items():
    k = rd(d, 'Kernel_ON_Annual')
    for y in (2027, 2030, 2032, 2040, 2050, 2056, 2060, 2075):
        x = decomp(k, y); cap = float(k.loc[y, 'capacity'])
        rows.append(dict(version=ver, policy=pol, year=y, capacity=cap, desired_over_capacity=x['desired_total'] / cap,
                         **{n + '_real': val for n, val in x.items()}, **{n + '_ratio': val / cap for n, val in x.items() if n != 'desired_total'}))
pd.DataFrame(rows).to_csv(OUT / 'Demand_Decomposition.csv', index=False, float_format='%.5f')

sup = []
for (ver, pol), d in RUNS.items():
    k = rd(d, 'Kernel_ON_Annual')
    for y in (2035, 2056, 2075):
        a, b = k.loc[2027], k.loc[y]
        r = dict(version=ver, policy=pol, to=y, total=math.log(b.capacity / a.capacity),
                 labour=.65 * math.log(b.capacity_labor_index / a.capacity_labor_index),
                 technology=math.log(b.capacity_technology / a.capacity_technology),
                 capital=.35 * math.log(b.capital_open / a.capital_open),
                 disruption=math.log(b.capacity_disruption / a.capacity_disruption))
        r['residual'] = r['total'] - r['labour'] - r['technology'] - r['capital'] - r['disruption']
        sup.append(r)
pd.DataFrame(sup).to_csv(OUT / 'Supply_Decomposition.csv', index=False, float_format='%.6f')

rows = []
for (ver, pol), d in RUNS.items():
    k = rd(d, 'Kernel_ON_Annual').loc[2027:]
    for y in (2027, 2030, 2032, 2040, 2050, 2056, 2060, 2075):
        r = k.loc[y]
        wanted = r.F_repl_wanted + r.F_exp_wanted
        rows.append(dict(version=ver, policy=pol, year=y, investment_wanted_nominal=wanted, firm_investment_nominal=r.I_firm,
                         unrealised_by_rationing=r.RAT_unrealised_I_firm, delivery_ratio_prior=r.F_delivery_ratio,
                         target_capital=r.research_target_capital, capital_open=r.capital_open,
                         replacement_over_depreciation=(r.capital_firm_replacement_real + r.capital_firm_expansion_real)
                         / (r.depreciation_real * 0.6837),
                         gov_unexecuted_real=float(col(k, 'STRUCT_gov_unexecuted').loc[y] / r.defl),
                         export_unrealised_real=float(col(k, 'RAT_unrealised_X').loc[y] / r.defl),
                         household_unrealised_real=float(col(k, 'RAT_unrealised_C_hh').loc[y] / r.defl)))
pd.DataFrame(rows).to_csv(OUT / 'Investment_and_Unfilled.csv', index=False, float_format='%.5f')

# ---- one-at-a-time diagnostics (SQ, on the base-account version) ---------------------------------------------------------------
DIAG = [('D_BASE', '基準（固定行再構成のみ）'), ('D_GOV', '政府の物件費・投資を能力に比例（診断）'), ('D_EXP', '輸出を能力に比例（診断）'),
        ('D_GE', '政府と輸出の両方を能力に比例（診断）'), ('D_SHIFT', '消費から更新投資への振替を再開（旧規則）'),
        ('D_DW', '需要超過を投資目標へ反映（重み1）'), ('D_SP', '需給の価格反応を0.1→0.3'), ('D_IM', '輸入価格弾性を0.5→0.266（Work較正値）'),
        ('D_WAGE', '賃金の生産性・遅れ調整'), ('D_NR', '複合リスクなし'), ('D_AC0', '非労働成長0%'), ('T2', '一時被害を投資目標から除く')]
rows = []
for tag, label in DIAG:
    d = R / (f'X_{tag}' if tag != 'T2' else 'X_C_SQ')
    k = rd(d, 'Kernel_ON_Annual'); r = k.desired_volume / k.capacity
    rows.append(dict(run=d.name, label=label, dc_2027=r.loc[2027], dc_2032=r.loc[2032], dc_2040=r.loc[2040], dc_2050=r.loc[2050],
                     dc_2075=r.loc[2075], dc_mean_2030_2050=r.loc[2030:2050].mean(), dc_mean_2051_2075=r.loc[2051:2075].mean(),
                     excess_years_2030_2075=int((r.loc[2030:2075] > 1.0005).sum()), capacity_2050=k.capacity.loc[2050],
                     capacity_2075=k.capacity.loc[2075], capital_2075=k.capital_close.loc[2075]))
pd.DataFrame(rows).to_csv(OUT / 'Diagnostics.csv', index=False, float_format='%.4f')

# ---- self-checks (not independent verification) ----------------------------------------------------------------------------------
checks = []


def chk(run, name, value, tol):
    checks.append(dict(run=run, check=name, max_abs=float(value), tolerance=tol,
                       result='PASS' if float(value) <= tol else 'FAIL'))


mine = sorted(d for d in R.glob('X_*') if d.name not in ('X_T_OFF', 'X_T_SQ', 'X_T2_SQ', 'X_T3_SQ'))
for d in mine:
    if not (d / 'Volume_Measure_Annual.csv').exists():
        checks.append(dict(run=d.name, check='completed', max_abs=np.nan, tolerance=0, result='NOT_COMPLETED')); continue
    full = rd(d, 'Kernel_ON_Annual'); k = full.loc[2027:]
    m = col(k, 'capital_import_share'); un = col(k, 'STRUCT_gov_unexecuted') / k.defl
    chk(d.name, 'volume_identity', (k.real_volume - np.minimum(k.capacity, k.desired_volume - (1 - m) * un)).abs().max(), 1e-6)
    chk(d.name, 'capital_carry', (k.capital_open - k.capital_close.shift()).abs().max(), 1e-6)
    parts = sum(col(k, c) for c in ('capital_housing_real', 'capital_firm_real', 'capital_government_real', 'capital_npish_real'))
    chk(d.name, 'formation_components', (parts - k.capital_formation_gross_real).abs().max(), 1e-6)
    nl = sum(col(full, c) for c in full.columns if c.startswith('NL_'))
    chk(d.name, 'net_lending_sums_to_zero', nl.abs().max(), 1e-6)
    chk(d.name, 'nonnegative_capacity_capital', max(0.0, -min(k.capacity.min(), k.capital_close.min())), 0.0)
    dep = [c for c in full.columns if c.startswith('DEP_')]
    chk(d.name, 'nonnegative_deposits', max(0.0, -float(full[dep].min().min())), 1e-6)
    b = pd.read_csv(d / 'Balance_Sheets.csv')
    # Balance_Sheets 'flow' records the holder side only (derived FIN claims and liability legs have their own ledger keys),
    # so the roll-forward is checked on the non-FIN asset positions.
    q = b[(b.sector != 'FIN') & (b.open_liability == 0) & (b.close_liability == 0)]
    chk(d.name, 'stock_flow_nonFIN_asset_positions', (q.close_asset - q.open_asset - q.flow - q.revaluation).abs().max(), 1e-6)
    g = b.groupby(['year', 'instrument'])[['close_asset', 'close_liability']].sum()
    g = g.loc[g.index.get_level_values(1).isin(['DEP', 'LOAN', 'BOND'])]
    chk(d.name, 'instrument_assets_equal_liabilities', (g.close_asset - g.close_liability).abs().max(), 1e-6)
    c = rd(d, 'Credit_Annual').loc[2027:]
    chk(d.name, 'nonnegative_credit', max(0.0, -float(c[['executed_nfc', 'loans_nfc_close', 'arrears_nfc_close']].min().min())), 1e-6)
    e = rd(d, 'External_Finance_Annual').loc[2027:]
    j = pd.read_csv(d / 'External_Finance_Journal.csv')
    conv = j.groupby('year')['converted_to_bond_or_settled'].sum().reindex(e.index).fillna(0.) if 'converted_to_bond_or_settled' in j else 0.
    chk(d.name, 'export_claim_rollforward', (e.closing_export_claim - (e.opening_export_claim + e.export_new_unpaid - e.export_old_recovery - conv)).abs().max(), 1e-6)
    if 'BASE_account' in full and isinstance(full.loc[2026, 'BASE_account'], str):
        r = full.loc[2026]
        chk(d.name, 'base_year_expenditure_identity', abs(r.gdp_expenditure_side - r.gdp_nominal), 1e-6)
        chk(d.name, 'base_year_income_identity', abs(r.comp_total + r.os_total + r.cfc_model_nominal + r.tprod - r.subs - r.gdp_nominal), 1e-6)


def same(a, b, name, upto=None):
    x = rd(a, 'Kernel_ON_Annual'); y = rd(b, 'Kernel_ON_Annual')
    if upto:
        x, y = x.loc[:upto], y.loc[:upto]
    y = y.loc[x.index.intersection(y.index)]; x = x.loc[y.index]
    cols = [c for c in x.columns if c in y.columns and pd.api.types.is_numeric_dtype(x[c]) and x[c].dtype != bool]
    texts = [c for c in x.columns if c in y.columns and c not in cols and not x[c].fillna('').astype(str).equals(y[c].fillna('').astype(str))]
    chk(a.name, name + '_text', len(texts), 0)
    chk(a.name, name, float(np.nanmax((x[cols] - y[cols]).abs().values)), 1e-6)


same(R / 'X_P_SQ', P / 'X_PI_SQ', 'switches_off_equals_prior_2026_2075')
for tag in ('I', 'C'):
    for p in ('SQ', 'F2', 'N3'):
        same(R / f'X_{tag}30_{p}', R / f'X_{tag}_{p}', 'period_independence_2027_2056', 2056)
pd.DataFrame(checks).to_csv(OUT / 'Checks.csv', index=False, float_format='%.3e')
c = pd.DataFrame(checks); print(c.groupby(['check', 'result']).size().to_string())
