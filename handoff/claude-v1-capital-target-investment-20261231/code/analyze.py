"""Annual tables, investment chain, capital and capacity decomposition, self-checks -> ../out/*.csv
Run:  python3 -I -B analyze.py <runs_new> <runs_previous> <demography.csv> <out>
<runs_previous> = runs of the previous study (a3338be8): X_C_SQ, X_C_F2, X_C_N3."""
import math
import sys
from pathlib import Path
import numpy as np, pandas as pd

R, P, Q, DEMO, PLUS, OUT = (Path(a) for a in sys.argv[1:7])     # new runs, previous study, -0.5% base, demography, Plus Annual.csv
OUT.mkdir(exist_ok=True)
K0 = 3.660510817795365 * 580          # capital at which the production function gives 580 (CapitalScope)
BIZ_SHARE = 0.6836530                 # NFC + FIN share of depreciation (base-year CFC shares)
SIGMA = 0.199                         # BOJ WP 18-E-20, posterior mean for Japan
POL = ('SQ', 'F', 'N3')
RUNS = {}
for p in POL:
    q = 'F2' if p == 'F' else p
    RUNS[('BASE', 'z', p)] = P / f'X_G_{p}'
    RUNS[('ONCE', 'z', p)] = P / f'X_H_{p}'
    RUNS[('PREV', 'z', p)] = P / f'X_K_{p}'
    RUNS[('NEW', 'z', p)] = R / f'X_R_{p}'
    RUNS[('BASE', 'm05', p)] = Q / f'X_C_{q}'
    RUNS[('NEW', 'm05', p)] = R / f'X_RM_{p}'
for v, t in (('SUB', 'S'), ('LONG', 'L'), ('NEWLONG', 'RL'), ('NEWLO', 'RLO'), ('NEWHI', 'RHI'), ('SLACKBASE', 'GS'), ('SLACKNEW', 'RS')):
    RUNS[(v, 'z', 'SQ')] = R / f'X_{t}_SQ'
LABEL = dict(BASE='基準', ONCE='二重適用の除去のみ', SUB='代替弾力性のみ', LONG='価格の長期窓のみ', NEW='今回の研究候補',
             NEWLO='候補（弾力性0.142）', NEWHI='候補（弾力性0.251）', NEWLONG='候補＋価格の長期窓', PREV='前回の限定修正（非推奨を含む）',
             SLACKBASE='基準・能力1.2倍（診断）', SLACKNEW='候補・能力1.2倍（診断）')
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
    })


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
                     capital_price=math.log(t.capital_output_ratio_target / s.capital_output_ratio_target) / .65)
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
    ref = 'SLACKBASE' if v == 'SLACKNEW' else 'BASE'
    if v in ('BASE', 'SLACKBASE'):
        continue
    b0 = A[(ref, g, p)]
    for y in (2035, 2056, 2075):
        s, t = a.loc[:y], b0.loc[:y]
        rows.append(dict(version=v, growth=g, policy=p, to=y, label=LABEL[v],
            firm_investment_sum_diff=s.firm_investment_real.sum() - t.firm_investment_real.sum(),
            capital_end_diff=s.capital_close.iloc[-1] - t.capital_close.iloc[-1],
            capacity_end_diff=s.capacity.iloc[-1] - t.capacity.iloc[-1],
            real_gdp_sum_diff=s.real_gdp.sum() - t.real_gdp.sum(),
            consumption_sum_diff=s.consumption_real.sum() - t.consumption_real.sum(),
            housing_sum_diff=s.housing_real.sum() - t.housing_real.sum(),
            government_investment_sum_diff=s.government_investment_real.sum() - t.government_investment_real.sum(),
            first_year_consumption_lower=next((int(x) for x in s.index if s.consumption_real[x] < t.consumption_real[x] - 1e-6), 0),
            years_consumption_lower=int((s.consumption_real < t.consumption_real - 1e-6).sum()),
            desired_over_capacity_end_diff=s.desired_over_capacity.iloc[-1] - t.desired_over_capacity.iloc[-1],
            arrears_peak=s.nfc_arrears.max(), arrears_peak_base=t.nfc_arrears.max(),
            rejected_years=int(s.screening_reason.astype(str).str.startswith('REJECT').sum()),
            rejected_years_base=int(t.screening_reason.astype(str).str.startswith('REJECT').sum())))
pd.DataFrame(rows).to_csv(OUT / 'Version_Effects.csv', index=False, float_format='%.6f')

pl = pd.read_csv(PLUS)
rows = []
for p in POL:
    for label, src in (('正式V1', ('OFFICIAL', p)), ('Plus統合研究（−0.5%）', ('F_LEDGER50' if p == 'F' else 'INT2075', p))):
        x = pl[(pl.version == src[0]) & (pl.policy == src[1]) & (pl.year == 2055)]
        assert len(x) == 1, (src, len(x))
        rows.append(dict(source=label, policy=p, year=2055, real_gdp=float(x.real_gdp.iloc[0]),
                         capacity=float(x.capacity.iloc[0]) if pd.notna(x.capacity.iloc[0]) else np.nan))
    for v, g in (('BASE', 'm05'), ('NEW', 'm05'), ('BASE', 'z'), ('NEW', 'z')):
        rows.append(dict(source=f"本研究 {LABEL[v]}（{'0%' if g == 'z' else '−0.5%'}）", policy=p, year=2055,
                         real_gdp=A[(v, g, p)].real_gdp[2055], capacity=A[(v, g, p)].capacity[2055]))
pd.DataFrame(rows).to_csv(OUT / 'Terminal_2055.csv', index=False, float_format='%.4f')

# ---- self-checks by the author (not independent verification) --------------------------------------------------------------------
checks = []


def chk(run, name, value, tol):
    checks.append(dict(run=run, check=name, max_abs=float(value), tolerance=tol, result='PASS' if float(value) <= tol else 'FAIL'))


for d in sorted(R.glob('X_*')):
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


same(R / 'X_O_SQ', P / 'X_G_SQ', 'switches_off_equals_prior_SQ')
same(R / 'X_O_N3', P / 'X_G_N3', 'switches_off_equals_prior_N3')
for a, b in (('R30_SQ', 'R_SQ'), ('R30_F', 'R_F'), ('R30_N3', 'R_N3')):
    same(R / f'X_{a}', R / f'X_{b}', 'period_independence_2027_2056', 2056)
# the new target rule as implemented: ln(v_t / v_2027) = sigma x ln(rel_2027 / rel_t); components of firm investment add up
for (v, g, p), d in RUNS.items():
    if d.parent != R:
        continue
    k = rd(d, 'Kernel_ON_Annual').loc[2027:]
    sig = dict(NEWLO=0.142, NEWHI=0.251, BASE=1.0, LONG=1.0, SLACKBASE=1.0).get(v, SIGMA)
    gap = (np.log(k.STRUCT_ratio / k.STRUCT_ratio.iloc[0]) - sig * np.log(k.CAP_price_over_domestic.iloc[0] / k.CAP_price_over_domestic)).abs().max()
    chk(d.name, 'target_ratio_follows_stated_elasticity', gap, 1e-9)
    chk(d.name, 'firm_replacement_plus_expansion', (k.capital_firm_replacement_real + k.capital_firm_expansion_real - k.capital_firm_real).abs().max(), 1e-6)
# The two slack-capacity diagnostics multiply capacity by 1.2 on purpose, so the standard capacity formula check fails for them
# (left as FAIL).  The formula including the scale is checked separately at the same tolerance.
for t in ('X_GS_SQ', 'X_RS_SQ'):
    k = rd(R / t, 'Kernel_ON_Annual').loc[2027:]
    cap = 1.2 * 580 * k.capacity_technology * k.capacity_disruption * ((k.capital_open - k.b10_damage) / K0) ** .35 * k.capacity_labor_index ** .65
    chk(t, 'capacity_formula_including_diagnostic_scale_1.2', (cap - k.capacity).abs().max(), 1e-6)
c = pd.DataFrame(checks); c.to_csv(OUT / 'Checks.csv', index=False, float_format='%.3e')
print(c.groupby(['check', 'result']).size().to_string())
