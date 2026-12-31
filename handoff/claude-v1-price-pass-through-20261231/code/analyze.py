"""Annual tables, investment chain, capital and capacity decomposition, self-checks -> ../out/*.csv
Run:  python3 -I -B analyze.py <runs_new> <runs_previous> <demography.csv> <out>
<runs_previous> = runs of the previous study (a3338be8): X_C_SQ, X_C_F2, X_C_N3."""
import math
import sys
from pathlib import Path
import numpy as np, pandas as pd

R, P, Q, DEMO, OUT = (Path(a) for a in sys.argv[1:6])     # new runs, 0% base (61a3f00f), -0.5% base, demography, output
OUT.mkdir(exist_ok=True)
K0 = 3.660510817795365 * 580          # capital at which the production function gives 580 (CapitalScope)
BIZ_SHARE = 0.6836530                 # NFC + FIN share of depreciation (base-year CFC shares)
POL = ('SQ', 'F', 'N3')
RUNS = {}
for p in POL:
    RUNS[('BASE', 'z', p)] = P / f'X_G_{p}'
    RUNS[('W', 'z', p)] = R / f'X_W_{p}'          # previous study: wage reaction only
    RUNS[('WK', 'z', p)] = R / f'X_WK_{p}'        # previous study: wage reaction + investment link
    RUNS[('P', 'z', p)] = R / f'X_P_{p}'
    RUNS[('PW', 'z', p)] = R / f'X_PW_{p}'
    RUNS[('PWK', 'z', p)] = R / f'X_PWK_{p}'
for p in ('SQ', 'N3'):
    RUNS[('BASE', 'm05', p)] = Q / f'X_C_{p}'
RUNS[('P', 'm05', 'SQ')] = R / 'X_PM_SQ'
for v in ('PT1', 'PS'):
    RUNS[(v, 'z', 'SQ')] = R / f'X_{v}_SQ'
LABEL = dict(BASE='基準', W='賃金反応のみ', WK='賃金反応＋投資接続', P='価格転嫁のみ', PW='価格転嫁＋賃金反応', PWK='価格転嫁＋賃金反応＋投資接続',
             PT1='賃金が値上げに全面連動（感度）', PS='強い転嫁・賃金連動なし（感度）')
GAMMA = dict(W=0.3, WK=0.3, PW=0.3, PWK=0.3, PT1=0.3, PS=0.3)
PASS = dict(P=(0.5, 0.5), PW=(0.5, 0.5), PWK=(0.5, 0.5), PT1=(0.5, 1.0), PS=(0.8, 0.0))
YEARS = (2027, 2030, 2035, 2040, 2050, 2056, 2058, 2060, 2075)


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
    k = rd(d, 'Kernel_ON_Annual').loc[2027:]; v = rd(d, 'Volume_Measure_Annual').reindex(k.index)
    c = rd(d, 'Credit_Annual').reindex(k.index); e = rd(d, 'External_Finance_Annual').reindex(k.index)
    q = rd(d, 'Investment_Price_Annual').investment_price.reindex(k.index)
    Pr = k.defl
    dep = k.depreciation_real; formation = k.capital_formation_gross_real; firm = k.capital_firm_real
    biz_dep = dep * BIZ_SHARE
    wanted = (k.F_repl_wanted + k.F_exp_wanted) / q
    ordered = (k.F_fin_repl + k.F_fin_exp) / q
    return pd.DataFrame({
        # output and demand
        'real_gdp': v.real_gdp_constant_price, 'nominal_gdp': k.gdp_nominal, 'price_level': Pr,
        'real_gdp_per_capita_man_yen': v.real_gdp_constant_price * 1e12 / POP.reindex(k.index) / 1e4,
        'capacity': k.capacity, 'desired_real': k.desired_volume, 'executed_real': k.real_volume,
        'desired_over_capacity': k.desired_volume / k.capacity, 'utilization_pct': 100 * k.real_volume / k.capacity,
        'consumption_real': k.HH_consumption / Pr, 'disposable_income_real': k.HH_disposable / Pr,
        # investment chain (firm = non-financial + financial corporations, real)
        'capital_target': k.research_target_capital, 'capital_open': k.capital_open,
        'target_user_cost': k.STRUCT_k_supply, 'target_sales': k.STRUCT_k_demand, 'capital_output_ratio_target': k.STRUCT_ratio,
        'demand_pressure': k.research_demand_pressure, 'return_factor': k.research_return_factor,
        'target_added_by_demand': k.research_incremental_target_capital,
        'firm_investment_desired': wanted, 'firm_investment_ordered': ordered, 'firm_investment_real': firm,
        'firm_depreciation': biz_dep, 'firm_replacement': np.minimum(firm, biz_dep), 'firm_net_addition': firm - biz_dep,
        'firm_desired_minus_depreciation': wanted - biz_dep, 'firm_unfunded': wanted - ordered, 'firm_rationed': ordered - firm,
        'formation_real': formation, 'depreciation_real': dep, 'net_formation_real': formation - dep,
        'capital_close': k.capital_close, 'ration_scale': k.RAT_scale,
        # profit, credit, external
        'nfc_surplus_net': k.os_nfc, 'operating_surplus_pct_gdp': 100 * (k.os_nfc + k.os_fin) / k.gdp_nominal,
        'wage_share_pct': 100 * k.comp_total / k.gdp_nominal,
        'credit_requested_nfc': c.demand_nfc, 'credit_executed_nfc': c.executed_nfc, 'nfc_operating_cash': c.signed_operating_cash,
        'screening_reason': c.bank_nfc_screen_reason, 'loans_nfc_close': c.loans_nfc_close, 'nfc_arrears': c.arrears_nfc_close,
        'export_claim': e.closing_export_claim, 'export_claim_over_gdp_pct': 100 * e.closing_export_claim / k.gdp_nominal,
        'government_debt_ratio_pct': 100 * col(k, 'gg_debt', np.nan) / k.gdp_nominal,
        # supply factors
        'technology': k.capacity_technology, 'labour_index': k.capacity_labor_index,
        'disruption': k.capacity_disruption, 'damage': k.b10_damage,
        # factor prices, expectations, capital intensity
        'relative_capital_price': k.CAP_price_over_domestic,
        'wage_over_capital_price_index': (k.wage_bill / k.capacity_labor_index / q) / (k.wage_bill / k.capacity_labor_index / q).iloc[0],
        'capital_per_labour_index': (k.capital_open / k.capacity_labor_index) / (k.capital_open / k.capacity_labor_index).iloc[0],
        'capital_over_capacity': k.capital_open / k.capacity,
        'expected_sales': k.research_expected_sales, 'observed_return_pct': 100 * k.research_lagged_return,
        'engine_replacement': k.capital_firm_replacement_real, 'engine_expansion': k.capital_firm_expansion_real,
        'housing_real': k.capital_housing_real, 'government_investment_real': k.capital_government_real,
        # labour market proxy (same formula for every run), wages, prices, household and fiscal flows
        'labour_tightness_pct': 100 * tightness(k), 'wage_premium': col(k, 'WS_premium', 1.0),
        'labour_cost_share_pct': 100 * (k.comp_total + k.employer_contribution) / k.gdp_nominal, 'pass_through_price_pct': 100 * (np.exp(col(k, 'PC_q')) - 1),
        'price_over_labour_cost': k.gdp_nominal / (k.comp_total + k.employer_contribution),
        'nominal_wage_index': (k.wage_bill / k.capacity_labor_index) / (k.wage_bill / k.capacity_labor_index).iloc[0],
        'real_wage_index': (k.wage_bill / k.capacity_labor_index / k.defl) / (k.wage_bill / k.capacity_labor_index / k.defl).iloc[0],
        'inflation_pct': 100 * (k.defl / k.defl.shift().fillna(k.defl.iloc[0]) - 1),
        'tax_real': k.nominal_tax / k.defl, 'contributions_real': k.contributions / k.defl,
        'writeoff_nfc': col(c, 'research_writeoff_nfc'),
    })


def tightness(k):
    """(Yd/Yc) x ((K/Yc)/kappa_2027)^(a/(1-a)) - 1, Yc = capacity without the temporary event loss."""
    yc = k.capacity / k.capacity_disruption
    kappa = (k.capital_open - k.b10_damage) / yc
    return (k.desired_volume / yc) * (kappa / kappa.iloc[0]) ** (.35 / .65) - 1


data = pd.concat([annual(d).reset_index().assign(version=v, growth=g, policy=p) for (v, g, p), d in RUNS.items()])
head = ['version', 'growth', 'policy', 'year']
data = data[head + [c for c in data.columns if c not in head]]
data.to_csv(OUT / 'Annual.csv', index=False, float_format='%.6f')

rows, bind, dec, cum, tgt = [], [], [], [], []
for (v, g, p), d in RUNS.items():
    a = annual(d)
    for name, x, y in (('FY2027-2056', 2027, 2056), ('FY2027-2075', 2027, 2075)):
        s = a.loc[x:y]
        rows.append(dict(version=v, growth=g, policy=p, period=name, years=len(s),
                         real_gdp_end=s.real_gdp.iloc[-1], real_gdp_sum=s.real_gdp.sum(), consumption_real_sum=s.consumption_real.sum(),
                         capacity_end=s.capacity.iloc[-1], capital_end=s.capital_close.iloc[-1],
                         firm_investment_sum=s.firm_investment_real.sum(), firm_investment_zero_years=int((s.firm_investment_real <= .01).sum()),
                         desired_over_capacity_mean=s.desired_over_capacity.mean(), excess_years=int((s.desired_over_capacity > 1.0005).sum()),
                         full_utilization_years=int((s.utilization_pct >= 99.9).sum()),
                         surplus_pct_end=s.operating_surplus_pct_gdp.iloc[-1], surplus_negative_years=int((s.operating_surplus_pct_gdp < 0).sum()),
                         credit_rejected_years=int(s.screening_reason.astype(str).str.startswith('REJECT').sum()),
                         credit_executed_sum=s.credit_executed_nfc.sum(), export_claim_pct_end=s.export_claim_over_gdp_pct.iloc[-1]))
        # which constraint operates (years)
        bind.append(dict(version=v, growth=g, policy=p, period=name, years=len(s),
                         target_below_current_capital=int((s.capital_target < s.capital_open - .01).sum()),
                         funding_or_credit_cuts_orders=int((s.firm_unfunded > .01).sum()),
                         rationing_cuts_delivery=int((s.ration_scale < .999).sum()),
                         return_gate_limits_demand_signal=int(((s.demand_pressure > 1) & (s.return_factor < .999)).sum()),
                         return_factor_zero=int((s.return_factor <= .001).sum()),
                         credit_rejected=int(s.screening_reason.astype(str).str.startswith('REJECT').sum())))
        cum.append(dict(version=v, growth=g, policy=p, period=name, depreciation=s.firm_depreciation.sum(),
                        desired=s.firm_investment_desired.sum(), delivered=s.firm_investment_real.sum(),
                        desired_minus_depreciation=s.firm_desired_minus_depreciation.sum(), unfunded=s.firm_unfunded.sum(),
                        rationed=s.firm_rationed.sum(), net_addition=s.firm_net_addition.sum()))
    for y in (2056, 2075):
        # user-cost target: ln K* = (ln v + ln technology)/0.65 + ln labour + const, v = target capital/output ratio
        s, t = a.loc[2027], a.loc[y]
        total = math.log(t.target_user_cost / s.target_user_cost)
        parts = dict(labour=math.log(t.labour_index / s.labour_index), technology=math.log(t.technology / s.technology) / .65,
                     capital_price=math.log(t.capital_output_ratio_target / s.capital_output_ratio_target) / .65,
                     wage_premium=math.log(t.wage_premium / s.wage_premium) * dict(WK=1.0, WKS=0.199, WKH=1.0, WKA=1.0).get(v, 0.0))
        tgt.append(dict(version=v, growth=g, policy=p, to=y, total=total, **parts, residual=total - sum(parts.values())))
        r = dict(version=v, growth=g, policy=p, to=y, total=math.log(t.capacity / s.capacity),
                 labour=.65 * math.log(t.labour_index / s.labour_index), technology=math.log(t.technology / s.technology),
                 capital=.35 * math.log((t.capital_open - t.damage) / (s.capital_open - s.damage)),
                 disruption=math.log(t.disruption / s.disruption))
        r['residual'] = r['total'] - r['labour'] - r['technology'] - r['capital'] - r['disruption']
        r['capital_multiple_to_offset_labour'] = math.exp(-r['labour'] / .35)
        r['capital_multiple_actual'] = math.exp(r['capital'] / .35)
        dec.append(r)
pd.DataFrame(rows).to_csv(OUT / 'Summary.csv', index=False, float_format='%.4f')
pd.DataFrame(bind).to_csv(OUT / 'Binding_Constraints.csv', index=False)
pd.DataFrame(cum).to_csv(OUT / 'Firm_Capital_Cumulative.csv', index=False, float_format='%.4f')
pd.DataFrame(tgt).to_csv(OUT / 'Target_Capital_Decomposition.csv', index=False, float_format='%.6f')
pd.DataFrame(dec).to_csv(OUT / 'Capacity_Decomposition.csv', index=False, float_format='%.6f')

A = {key: annual(d) for key, d in RUNS.items()}
rows = []
for (v, g, p), a in A.items():
    if v == 'BASE':
        continue
    b0 = A[('BASE', g, p)]
    for y in (2035, 2056, 2075):
        s, t = a.loc[:y], b0.loc[:y]
        d = lambda c: s[c].iloc[-1] - t[c].iloc[-1]
        S = lambda c: s[c].sum() - t[c].sum()
        rows.append(dict(version=v, growth=g, policy=p, to=y, label=LABEL[v],
            firm_investment_sum_diff=S('firm_investment_real'), capital_end_diff=d('capital_close'), capacity_end_diff=d('capacity'),
            real_gdp_sum_diff=S('real_gdp'), consumption_sum_diff=S('consumption_real'), labour_cost_share_end_pt=d('labour_cost_share_pct'), price_level_end_pct=100 * (s.price_level.iloc[-1] / t.price_level.iloc[-1] - 1),
            real_wage_end_pct=100 * (s.real_wage_index.iloc[-1] / t.real_wage_index.iloc[-1] - 1),
            capital_per_labour_end_pct=100 * (s.capital_per_labour_index.iloc[-1] / t.capital_per_labour_index.iloc[-1] - 1),
            labour_share_end_pt=d('wage_share_pct'), surplus_pct_end_pt=d('operating_surplus_pct_gdp'),
            tightness_end_pt=d('labour_tightness_pct'), desired_over_capacity_end_diff=d('desired_over_capacity'),
            tax_real_sum_diff=S('tax_real'), contributions_real_sum_diff=S('contributions_real'),
            years_consumption_lower=int((s.consumption_real < t.consumption_real - 1e-6).sum()),
            surplus_negative_years=int((s.operating_surplus_pct_gdp < 0).sum()), surplus_negative_years_base=int((t.operating_surplus_pct_gdp < 0).sum()),
            arrears_peak=s.nfc_arrears.max(), arrears_peak_base=t.nfc_arrears.max(), writeoff_sum=s.writeoff_nfc.sum(), writeoff_sum_base=t.writeoff_nfc.sum(),
            rejected_years=int(s.screening_reason.astype(str).str.startswith('REJECT').sum()),
            rejected_years_base=int(t.screening_reason.astype(str).str.startswith('REJECT').sum())))
pd.DataFrame(rows).to_csv(OUT / 'Version_Effects.csv', index=False, float_format='%.6f')

# ---- self-checks by the author (not independent verification) --------------------------------------------------------------------
checks = []


def chk(run, name, value, tol):
    checks.append(dict(run=run, check=name, max_abs=float(value), tolerance=tol, result='PASS' if float(value) <= tol else 'FAIL'))


for d in sorted(R.glob('X_P*')):   # this study's runs only; the two FAILs of the earlier diagnostics stay in their delivery
    if not (d / 'Volume_Measure_Annual.csv').exists():
        checks.append(dict(run=d.name, check='completed', max_abs=np.nan, tolerance=0, result='NOT_COMPLETED')); continue
    full = rd(d, 'Kernel_ON_Annual'); k = full.loc[2027:]
    m = col(k, 'capital_import_share'); un = col(k, 'STRUCT_gov_unexecuted') / k.defl
    chk(d.name, 'volume_identity', (k.real_volume - np.minimum(k.capacity, k.desired_volume - (1 - m) * un)).abs().max(), 1e-6)
    chk(d.name, 'capital_carry', (k.capital_open - k.capital_close.shift()).abs().max(), 1e-6)
    parts = sum(col(k, c) for c in ('capital_housing_real', 'capital_firm_real', 'capital_government_real', 'capital_npish_real'))
    chk(d.name, 'formation_components', (parts - k.capital_formation_gross_real).abs().max(), 1e-6)
    cap = 580 * k.capacity_technology * k.capacity_disruption * ((k.capital_open - k.b10_damage) / K0) ** .35 * k.capacity_labor_index ** .65
    chk(d.name, 'capacity_formula', (cap - k.capacity).abs().max(), 1e-6)
    nl = sum(col(full, c) for c in full.columns if c.startswith('NL_'))
    chk(d.name, 'net_lending_sums_to_zero', nl.abs().max(), 1e-6)
    chk(d.name, 'nonnegative_capacity_capital', max(0.0, -min(k.capacity.min(), k.capital_close.min())), 0.0)
    dep = [c for c in full.columns if c.startswith('DEP_')]
    chk(d.name, 'nonnegative_deposits', max(0.0, -float(full[dep].min().min())), 1e-6)
    b = pd.read_csv(d / 'Balance_Sheets.csv')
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


def same(a, b, name, upto=None):
    x = rd(a, 'Kernel_ON_Annual'); y = rd(b, 'Kernel_ON_Annual')
    if upto:
        x, y = x.loc[:upto], y.loc[:upto]
    y = y.loc[x.index.intersection(y.index)]; x = x.loc[y.index]
    cols = [c for c in x.columns if c in y.columns and pd.api.types.is_numeric_dtype(x[c]) and x[c].dtype != bool]
    other = [c for c in x.columns if c in y.columns and c not in cols and not x[c].fillna('').astype(str).equals(y[c].fillna('').astype(str))]
    chk(a.name, name + '_columns', len(set(x.columns) ^ set(y.columns)), 0)
    chk(a.name, name + '_text', len(other), 0)
    chk(a.name, name, float(np.nanmax((x[cols] - y[cols]).abs().values)), 1e-6)


same(R / 'X_PO_SQ', P / 'X_G_SQ', 'switches_off_equals_prior_SQ')
same(R / 'X_PO_N3', P / 'X_G_N3', 'switches_off_equals_prior_N3')
same(R / 'X_P30_SQ', R / 'X_P_SQ', 'period_independence_2027_2056', 2056)
# the rules as implemented: recorded tightness and premium follow their formulas from the previous year's accepted row
for (v, g, p), d in RUNS.items():
    if v in PASS:
        k = rd(d, 'Kernel_ON_Annual')
        phi, th = PASS[v]
        sh = (k.comp_total + k.employer_contribution) / k.gdp_nominal
        q1 = k.PC_q.shift()
        press = np.log(sh.shift() / sh.loc[2027]) + (1 - th) * q1
        fac = np.clip(1 + (k.research_desired_volume.shift() / k.capacity.shift() - 1) / 0.05, 0, 1)
        want = q1 + 0.5 * ((phi - 0.15) * fac * np.maximum(0, press) - q1)
        chk(d.name, 'pass_through_follows_rule', (k.PC_q - want).loc[2028:].abs().max(), 1e-9)
        chk(d.name, 'pass_through_wage_factor', (k.PC_wage_factor - np.exp(-(1 - th) * k.PC_q + 0.5 * k.PC_dq)).loc[2027:].abs().max(), 1e-9)
    if v not in GAMMA:
        continue
    k = rd(d, 'Kernel_ON_Annual').loc[2027:]
    lag = tightness(k).shift()
    chk(d.name, 'recorded_tightness_is_lagged_formula', (k.WS_tight_lag - lag).loc[2028:].abs().max(), 1e-9)
    lam = 0.2
    want = np.exp(np.maximum(0, (1 - lam) * np.log(k.WS_premium.shift()) + GAMMA[v] * np.maximum(0, k.WS_tight_lag)))
    chk(d.name, 'premium_follows_rule', (k.WS_premium - want).loc[2028:].abs().max(), 1e-9)
    chk(d.name, 'firm_replacement_plus_expansion', (k.capital_firm_replacement_real + k.capital_firm_expansion_real - k.capital_firm_real).abs().max(), 1e-6)
c = pd.DataFrame(checks); c.to_csv(OUT / 'Checks.csv', index=False, float_format='%.3e')
print(c.groupby(['check', 'result']).size().to_string())
