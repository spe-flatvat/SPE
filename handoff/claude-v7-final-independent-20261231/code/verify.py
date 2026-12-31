"""Independent aggregation and checks of the v7 candidate.  Usage: verify.py <candidate> <rerun runs> <fixed raw> <out>
Reads run CSVs only; no code of the candidate is imported."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

CAND, RUNS, FIXED, OUT = (Path(a) for a in sys.argv[1:5])
CASES = {'ZERO_SQ': (0.0, 'SQ'), 'ZERO_F': (0.0, 'F'), 'ZERO_N3': (0.0, 'N3'), 'M05_SQ': (-0.005, 'SQ'), 'M05_F': (-0.005, 'F'), 'M05_N3': (-0.005, 'N3')}
K0 = 3.660510817795365 * 580
TOL = 1e-6
checks = []


def chk(scope, case, name, value, tol=TOL, note=''):
    checks.append(dict(scope=scope, case=case, check=name, max_abs=float(value), tolerance=tol, result='PASS' if float(value) <= tol else 'FAIL', note=note))


def rd(case, name, root=None):
    return pd.read_csv((root or RUNS) / f'X_{case}' / f'{name}.csv')


# 1. rerun against the preserved originals, file by file
files = []
for c in CASES:
    a = {p.name for p in (RUNS / f'X_{c}').glob('*.csv')}
    b = {p.name for p in (FIXED / f'X_{c}').glob('*.csv')}
    for n in sorted(a | b):
        x, y = RUNS / f'X_{c}' / n, FIXED / f'X_{c}' / n
        if not (x.exists() and y.exists()):
            files.append(dict(case=c, file=n, result='ONLY_RERUN' if x.exists() else 'ONLY_FIXED', max_abs=np.nan)); continue
        if x.read_bytes() == y.read_bytes():
            files.append(dict(case=c, file=n, result='SAME_BYTES', max_abs=0.0)); continue
        u, v = pd.read_csv(x), pd.read_csv(y)
        worst = np.inf
        if u.shape == v.shape and list(u.columns) == list(v.columns):
            num = [k for k in u.columns if pd.api.types.is_numeric_dtype(u[k]) and pd.api.types.is_numeric_dtype(v[k]) and u[k].dtype != bool]
            txt = [k for k in u.columns if k not in num and not u[k].fillna('').astype(str).equals(v[k].fillna('').astype(str))]
            d = np.abs(u[num].to_numpy(float) - v[num].to_numpy(float))
            same_nan = (np.isnan(u[num].to_numpy(float)) == np.isnan(v[num].to_numpy(float))).all()
            worst = float(np.nanmax(d)) if d.size and np.isfinite(d).any() else 0.0
            if txt or not same_nan:
                worst = np.inf
        files.append(dict(case=c, file=n, result='NUMERIC' if worst <= TOL else 'DIFF', max_abs=worst))
files = pd.DataFrame(files); files.to_csv(OUT / 'Rerun_File_Compare.csv', index=False)

# 2. annual keys and metrics from the run files
rows = []
for c, (g, p) in CASES.items():
    k = rd(c, 'Kernel_ON_Annual').set_index('year')
    v = rd(c, 'Volume_Measure_Annual').set_index('year')
    e = rd(c, 'External_Finance_Annual').set_index('year')
    b = rd(c, 'Balance_Sheets')
    h = b[b.sector == 'HH'].groupby('year')[['close_asset', 'close_liability']].sum()
    for y in range(2026, 2056):
        get = lambda t, col: float(t[col].get(y, np.nan)) if col in t else np.nan
        d = get(k, 'defl')
        rows.append(dict(growth=g, policy=p, year=y, real_gdp=get(v, 'real_gdp_constant_price') if y in v.index else get(k, 'real_gdp'), nominal_gdp=get(k, 'gdp_nominal'),
                         household_income=get(k, 'HH_disposable'), consumption_nominal=get(k, 'HH_consumption'),
                         consumption_real=get(k, 'HH_consumption') / d, market_consumption_nominal=get(k, 'HH_market_consumption'),
                         market_consumption_real=get(v, 'market_volume_constant_price'), saving_nominal=get(k, 'HH_saving'),
                         saving_real=get(k, 'HH_saving') / d, income_real=get(k, 'HH_disposable') / d, price_level=d,
                         household_deposits=get(k, 'DEP_HH'),
                         household_net_financial_assets=float(h.close_asset.get(y, np.nan) - h.close_liability.get(y, np.nan)),
                         firm_investment_real=get(k, 'capital_firm_real'), export_claim=get(e, 'closing_export_claim')))
A = pd.DataFrame(rows); A.to_csv(OUT / 'Annual_Independent.csv', index=False, float_format='%.9f')
pub = pd.read_csv(CAND / 'data/Annual.csv')
keys = ['growth', 'policy', 'year']
chk('annual', 'ALL', 'published_keys_180_unique', abs(len(pub) - 180) + int(pub.duplicated(keys).sum()), 0)
m = A.merge(pub, on=keys, suffixes=('', '_pub'))
chk('annual', 'ALL', 'keys_matched', abs(len(m) - 180), 0)
metric = []
for name in ('real_gdp', 'nominal_gdp', 'household_income', 'consumption_real', 'market_consumption_real', 'firm_investment_real', 'export_claim', 'price_level'):
    both = m[[name, name + '_pub']]
    have = both.dropna()
    one_sided = int((both.iloc[:, 0].isna() != both.iloc[:, 1].isna()).sum())
    diff = (have.iloc[:, 0] - have.iloc[:, 1]).abs()
    metric.append(dict(metric=name, compared=len(have), blank_only_one_side=one_sided, max_abs=diff.max() if len(diff) else np.nan))
    chk('annual', 'ALL', 'published_' + name, diff.max() if len(diff) else np.inf, TOL, f'compared={len(have)} one_side_blank={one_sided}')
pd.DataFrame(metric).to_csv(OUT / 'Metric_Differences.csv', index=False)

# 3. accounting, credit, foreign currency
fx = []
for c, (g, p) in CASES.items():
    k = rd(c, 'Kernel_ON_Annual').set_index('year'); k = k.loc[2027:]
    f = rd(c, 'ROW_Funding').set_index('year').loc[2027:]
    cr = rd(c, 'Credit_Annual').set_index('year').loc[2027:]
    e = rd(c, 'External_Finance_Annual').set_index('year').loc[2027:]
    b = rd(c, 'Balance_Sheets')
    j = rd(c, 'External_Finance_Journal')
    dr = rd(c, 'Debt_Roll_Annual')
    chk('account', c, 'years_2027_2055', abs(len(k) - 29) + abs(int(k.index.max()) - 2055), 0)
    q = b[(b.sector != 'FIN') & (b.open_liability == 0) & (b.close_liability == 0)]
    chk('account', c, 'stock_flow_nonFIN_assets', (q.close_asset - q.open_asset - q.flow - q.revaluation).abs().max())
    s = b.groupby(['year', 'instrument'])[['close_asset', 'close_liability']].sum()
    s = s.loc[s.index.get_level_values(1).isin(['DEP', 'LOAN', 'BOND'])]
    chk('account', c, 'instrument_assets_equal_liabilities', (s.close_asset - s.close_liability).abs().max())
    chk('account', c, 'net_lending_sums_to_zero', sum(k[x].fillna(0) for x in k.columns if x.startswith('NL_')).abs().max())
    chk('account', c, 'saving_identity', (k.HH_saving - (k.HH_disposable - k.HH_consumption)).abs().max())
    chk('account', c, 'capital_carry', (k.capital_open - k.capital_close.shift()).abs().max())
    cap = 580 * k.capacity_technology * k.capacity_disruption * ((k.capital_open - k.b10_damage) / K0) ** .35 * k.capacity_labor_index ** .65
    chk('account', c, 'capacity_formula', (cap - k.capacity).abs().max())
    dep = [x for x in k.columns if x.startswith('DEP_')]
    chk('account', c, 'nonnegative_deposits', max(0.0, -float(k[dep].min().min())))
    chk('account', c, 'nonnegative_credit', max(0.0, -float(cr[['executed_nfc', 'loans_nfc_close', 'arrears_nfc_close']].min().min())))
    chk('account', c, 'credit_executed_not_above_approved', (cr.executed_nfc - cr.approved_nfc).clip(lower=0).max())
    chk('account', c, 'external_journal_residual', j.residual.abs().max())
    chk('account', c, 'export_claim_continuity', (e.opening_export_claim - e.closing_export_claim.shift()).iloc[1:].abs().max())
    chk('account', c, 'debt_roll_identity', dr.identity_residual.abs().max())
    # foreign currency: finite opening stock, no return of bank-bought currency (BASE)
    chk('fx', c, 'opening_stock_600', abs(f.row_fx_cash_open.iloc[0] - 600), 1e-9)
    chk('fx', c, 'stock_rollforward_BASE', (f.row_fx_cash_close - (f.row_fx_cash_open - f.row_fx_cash_paid + f.row_fx_import_received)).abs().max())
    chk('fx', c, 'stock_continuity', (f.row_fx_cash_open - f.row_fx_cash_close.shift()).iloc[1:].abs().max())
    chk('fx', c, 'no_recycle_column', int('row_fx_recycled' in f), 0)
    chk('fx', c, 'conversion_within_capacity', (f.fx_converted - f.fx_capacity).clip(lower=0).max())
    empty = f.index[f.row_fx_cash_close < 1e-6]
    rej = cr.index[(cr.demand_nfc > 1e-6) & (cr.executed_nfc <= 1e-6)]
    fx.append(dict(case=c, stock_paid=f.row_fx_cash_paid.sum(), import_fx_received=f.row_fx_import_received.sum(), stock_2055=f.row_fx_cash_close.iloc[-1],
                   first_empty_year=int(empty.min()) if len(empty) else '', refused_years=len(rej), first_refused=int(rej.min()) if len(rej) else '',
                   export_claim_2055=e.closing_export_claim.iloc[-1], arrears_nfc_max=cr.arrears_nfc_close.max()))
pd.DataFrame(fx).to_csv(OUT / 'FX_Trace.csv', index=False)

# 4. F: guarded LEDGER repayment
ftrace = []
for c in ('ZERO_F', 'M05_F'):
    r = rd(c, 'F_Rebate_Annual').set_index('year')
    led = rd(c, 'F_Defer_Ledger')
    total = rd(c, 'Debt_Roll_Annual').query("holder == 'TOTAL'").set_index('year')
    ent = rd(c, 'Debt_Roll_Entries')
    k = rd(c, 'Kernel_ON_Annual').set_index('year')
    chk('F', c, 'planned_50_50', (r.planned_rebate - r.planned_repayment).abs().max())
    chk('F', c, 'pool_equals_plans', (r['pool'] - r.planned_rebate - r.planned_repayment).abs().max())
    chk('F', c, 'repayment_not_above_opening_cash', (r.repayment_paid - r.repayment_opening_cash).clip(lower=0).max())
    due = r.repayment_due.fillna(0); free = r.free_cash.fillna(0)
    chk('F', c, 'repayment_not_above_due_or_free_cash', np.maximum(r.repayment_paid - due, r.repayment_paid - free).clip(lower=0).max())
    chk('F', c, 'redemption_equals_debt_roll_total_row', (r.repayment_paid - total.extra_redemption.reindex(r.index).fillna(0)).abs().max())
    by = led.groupby('year')[['executed_repayment', 'executed_rebate']].sum().reindex(r.index).fillna(0)
    chk('F', c, 'ledger_executed_equals_repayment_paid', (by.executed_repayment - r.repayment_paid).abs().max())
    chk('F', c, 'ledger_executed_equals_rebate_booked', (by.executed_rebate - r.rebate_booked).abs().max())
    # each source year is allocated once; later rows only draw down what is left
    bal, seen, worst, short_first = {}, {}, {'planned': 0.0, 'roll': 0.0, 'balance': 0.0}, 0.0
    for y in r.index:
        for _, z in led[led.year == y].iterrows():
            key = int(z.source_year)
            if key not in seen:
                seen[key] = (z.planned_repayment, z.planned_rebate); bal[key] = [z.planned_repayment, z.planned_rebate]
                worst['planned'] = max(worst['planned'], abs(key - (y - 1)))
            worst['planned'] = max(worst['planned'], abs(z.planned_repayment - seen[key][0]), abs(z.planned_rebate - seen[key][1]))
            bal[key][0] -= z.executed_repayment; bal[key][1] -= z.executed_rebate
            worst['roll'] = max(worst['roll'], abs(bal[key][0] - z.unexecuted_repayment), abs(bal[key][1] - z.unexecuted_rebate), -bal[key][0], -bal[key][1])
            # within one source year the repayment leg is served before the rebate leg
            if z.executed_rebate > 1e-9:
                short_first = max(short_first, z.unexecuted_repayment)
        worst['balance'] = max(worst['balance'], abs(sum(v[0] for v in bal.values()) - r.deferred_repayment_balance[y]),
                               abs(sum(v[1] for v in bal.values()) - r.deferred_rebate_balance[y]))
    chk('F', c, 'ledger_allocated_once_previous_year', worst['planned'], 1e-9)
    chk('F', c, 'ledger_drawdown_identity_nonnegative', worst['roll'])
    chk('F', c, 'ledger_outstanding_equals_balances', worst['balance'])
    chk('F', c, 'repayment_leg_before_rebate_leg_same_source', short_first)
    old = led[(led.source_year < led.year - 1) & (led.executed_repayment + led.executed_rebate > 0)]
    later = led[(led.source_year == led.year - 1) & led.year.isin(old.year)]
    chk('F', c, 'older_backlog_only_after_current_year_is_served', float((later.unexecuted_repayment + later.unexecuted_rebate).max()) if len(later) else 0.0)
    chk('F', c, 'government_deposit_nonnegative', max(0.0, -float(k.DEP_GOV.loc[2027:].min())))
    t = ent.groupby(['year', 'instrument', 'side'])['delta'].sum().unstack('side').fillna(0)
    bond = t.xs('BOND', level='instrument')
    chk('F', c, 'bond_entries_asset_equals_liability', (bond.get('A', 0) - bond.get('L', 0)).abs().max())
    h = rd(c, 'Debt_Roll_Annual').query("holder != 'TOTAL'").groupby('year').extra_redemption.sum()
    chk('F', c, 'holder_redemptions_sum_to_total', (h - total.extra_redemption).abs().max())
    gm = rd(c, 'Government_Market').set_index('year')
    chk('F', c, 'government_cash_nonnegative', max(0.0, -float(gm[['government_cash_open', 'government_cash_close']].min().min())))
    chk('F', c, 'repayment_opening_cash_equals_prior_deposit', (r.repayment_opening_cash - k.DEP_GOV.shift().reindex(r.index)).abs()[r.repayment_paid > 0].max())
    for y in (2046, 2055):
        x = r.loc[y]
        ftrace.append(dict(case=c, year=y, planned_repayment=x.planned_repayment, planned_rebate=x.planned_rebate, opening_cash=x.repayment_opening_cash,
                           repayment_paid=x.repayment_paid, year_end_cash=x.repayment_year_end_cash, rebate_booked=x.rebate_booked,
                           deferred_repayment=x.deferred_repayment_balance, deferred_rebate=x.deferred_rebate_balance, status=x.status))
    ftrace.append(dict(case=c, year='2036-2055 total', planned_repayment=r.planned_repayment.sum(), planned_rebate=r.planned_rebate.sum(),
                       repayment_paid=r.repayment_paid.sum(), rebate_booked=r.rebate_booked.sum()))
pd.DataFrame(ftrace).to_csv(OUT / 'F_Trace.csv', index=False)
for c, want in (('ZERO_F', (22.922, 28.931)), ('M05_F', (15.932, 23.252))):
    x = rd(c, 'F_Rebate_Annual').set_index('year').loc[2055]
    chk('F', c, 'deferred_2055_matches_report', max(abs(x.deferred_repayment_balance - want[0]), abs(x.deferred_rebate_balance - want[1])), 5e-4)

# 5. N3 crisis deferral: the rate never moves in a deferred year
for c in ('ZERO_N3', 'M05_N3'):
    t = rd(c, 'Policy_Tax').set_index('year')
    hold = t.n3_reason.astype(str).str.startswith('DEFER')
    chk('N3', c, 'no_rate_change_in_deferred_years', t.rate_standard.diff().abs()[hold].fillna(0).max() if hold.any() else 0.0, 1e-12, f'deferred_years={int(hold.sum())}')
    chk('N3', c, 'executed_not_above_planned', (t.rate_standard - t.n3_planned).clip(lower=0).max(), 1e-12)

    n = rd(c, 'Debt_Roll_Annual').query("holder == 'TOTAL'").set_index('year').net_issue.loc[2050:]
    chk('N3', c, 'net_issue_not_positive_2050_2055', n.clip(lower=0).max(), TOL, ' '.join(f'{y}:{v:+.2f}' for y, v in n.items()))

# 6. switches in the case settings
for line in (CAND / 'config/Representative.txt').read_text().splitlines():
    name, pol, *env = line.split()
    keys_ = dict(x.split('=', 1) for x in env)
    bad = [x for x in keys_ if x.startswith(('SPE_PRICE_PASS', 'SPE_WAGE_SCARCITY', 'SPE_INVEST_WAGE', 'SPE_INVEST_SUBSTITUTION', 'SPE_PW_', 'SPE_RESEARCH_FX_RECYCLE', 'SPE_CAPITAL_RELATIVE', 'SPE_REVIEW_'))]
    chk('switch', name, 'later_research_switches_absent', len(bad), 0, ' '.join(bad))
    chk('switch', name, 'end_growth_share_risk', int(keys_['END'] != '2055') + int(float(keys_['SPE_AC_GROWTH']) != CASES[name][0]) + int(keys_['SPE_RISK_CASE'] != 'COMPOUND') + int(keys_['SPE_SS_PREMIUM_REVISION'] != 'R100'), 0)
    chk('switch', name, 'ledger_only_for_F', int(('SPE_F_REPAY_FUNDABLE' in keys_) != (pol == 'F')), 0)

x = pd.DataFrame(checks); x.to_csv(OUT / 'Checks_Independent.csv', index=False, float_format='%.6e')
print('checks', x.result.value_counts().to_dict())
print(x[x.result != 'PASS'][['case', 'check', 'max_abs', 'note']].to_string(index=False))
print('files', files.result.value_counts().to_dict())
print(files[files.result != 'SAME_BYTES'].head(12).to_string(index=False))
print(pd.DataFrame(metric).to_string(index=False))
print(pd.DataFrame(fx).to_string(index=False))
