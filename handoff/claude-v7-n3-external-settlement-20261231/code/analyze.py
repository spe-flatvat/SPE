"""Collect annual series, summaries and the author's self-checks.  Usage: analyze.py <runs> <Plus data/Annual.csv> <out>"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

R, PLUS, OUT = (Path(a) for a in sys.argv[1:4])
K0 = 3.660510817795365 * 580
RUNS = {('BASE', 'z', 'N3'): 'B_N3', ('FIX', 'z', 'N3'): 'R_N3', ('BASE', 'z', 'SQ'): 'B_SQ', ('FIX', 'z', 'SQ'): 'R_SQ',
        ('BASE', 'z', 'F'): 'B_F2', ('FIX', 'z', 'F'): 'R_F', ('BASE', 'm05', 'N3'): 'BM_N3', ('FIX', 'm05', 'N3'): 'RM_N3',
        ('BASE', 'm05', 'SQ'): 'BM_SQ', ('FIX', 'm05', 'SQ'): 'RM_SQ', ('STOCK1200', 'z', 'N3'): 'RX_N3'}


def rd(r, n):
    return pd.read_csv(R / f'X_{r}' / f'{n}.csv').set_index('year')


def annual(r):
    k = rd(r, 'Kernel_ON_Annual'); e = rd(r, 'External_Finance_Annual'); c = rd(r, 'Credit_Annual'); f = rd(r, 'ROW_Funding')
    y = range(2027, int(c.index.max()) + 1)
    d = dict(real_gdp=k.real_volume, capacity=k.capacity, consumption_real=k.HH_consumption / k.defl, firm_investment_real=k.capital_firm_real,
             price_level=k.defl, nominal_gdp=k.gdp_nominal, government_debt=k.gg_debt, household_deposits=k.DEP_HH,
             export_claim=e.closing_export_claim, export_new_unpaid=e.export_new_unpaid, export_recovered_yen=e.export_old_recovery,
             fx_wanted=f.fx_wanted, fx_converted=f.fx_converted, bank_fx_securities=f.fx_face, row_fx_stock=f.row_fx_cash_close,
             row_coupon_paid=f.coupon_paid, row_principal_paid=f.principal_paid, row_bond_overdue=f.coupon_overdue + f.principal_overdue,
             nfc_operating_cash=c.signed_operating_cash if 'signed_operating_cash' in c else k.get('signed_operating_cash'),
             credit_requested=c.demand_nfc, credit_executed=c.executed_nfc, credit_refused=(c.demand_nfc - c.executed_nfc).clip(lower=0),
             loans_nfc=c.loans_nfc_close, arrears_nfc=c.arrears_nfc_close, principal_repaid_nfc=c.principal_nfc,
             writeoff_nfc=k.research_writeoff_nfc if 'research_writeoff_nfc' in k else 0 * k.defl,
             bank_assets=c.assets_close, bank_equity=c.equity_close, bank_capital_ratio_pct=100 * c.capital_ratio,
             bank_liquidity_ratio_pct=100 * c.liquidity_ratio, bank_screen_liquidity=c.signed_liquidity_at_screen,
             bank_reserve_only_liquidity=c.signed_reserve_only_liquidity)
    return pd.DataFrame({n: v.reindex(y) for n, v in d.items() if v is not None}, index=pd.Index(y, name='year'))


A = {key: annual(r) for key, r in RUNS.items()}
pd.concat([a.reset_index().assign(version=v, growth=g, policy=p) for (v, g, p), a in A.items()]).to_csv(OUT / 'Annual.csv', index=False, float_format='%.6f')
rows = []
for (v, g, p), a in A.items():
    for end in (2055, 2075):
        s = a.loc[:end]
        rej = s.index[(s.credit_requested > 1e-6) & (s.credit_executed <= 1e-6)]
        neg = s.index[s.nfc_operating_cash < 0]
        rows.append(dict(version=v, growth=g, policy=p, to=end, refused_years=len(rej), first_refused=min(rej) if len(rej) else '',
                         refused_sum=s.credit_refused.sum(), first_negative_operating_cash=min(neg) if len(neg) else '',
                         real_gdp_sum=s.real_gdp.sum(), consumption_sum=s.consumption_real.sum(), firm_investment_sum=s.firm_investment_real.sum(),
                         writeoff_sum=s.writeoff_nfc.sum(), arrears_peak=s.arrears_nfc.max(), bond_overdue_peak=s.row_bond_overdue.max(),
                         **{c: s[c].iloc[-1] for c in ('real_gdp', 'capacity', 'consumption_real', 'firm_investment_real', 'price_level', 'government_debt',
                                                       'export_claim', 'bank_fx_securities', 'bank_assets', 'bank_capital_ratio_pct',
                                                       'bank_liquidity_ratio_pct', 'bank_reserve_only_liquidity', 'nfc_operating_cash')}))
pd.DataFrame(rows).to_csv(OUT / 'Summary.csv', index=False, float_format='%.6f')

checks = []


def chk(run, name, value, tol):
    checks.append(dict(run=run, check=name, max_abs=float(value), tolerance=tol, result='PASS' if float(value) <= tol else 'FAIL'))


def same(a, b, name, upto=None):
    for table in ('Kernel_ON_Annual', 'External_Finance_Annual', 'Credit_Annual', 'ROW_Funding'):
        x, y = rd(a, table), rd(b, table)
        if upto:
            x, y = x.loc[:upto], y.loc[:upto]
        cols = [c for c in x.columns if c in y.columns and pd.api.types.is_numeric_dtype(x[c]) and x[c].dtype != bool]
        ok = len(x) == len(y) and set(x.columns) == set(y.columns)
        diff = np.nan_to_num((x[cols].values - y[cols].values).astype(float)) if ok else np.array([np.inf])
        other = [c for c in x.columns if ok and c not in cols and not x[c].fillna('').astype(str).reset_index(drop=True).equals(y[c].fillna('').astype(str).reset_index(drop=True))]
        chk(a, f'{name}_{table}', np.abs(diff).max() + len(other), 1e-6)


same('O_N3', 'B_N3', 'switch_off_equals_unpatched_plus_stage')
same('R30_N3', 'R_N3', 'period_independence_2027_2056', 2056)
p = pd.read_csv(PLUS); p = p[(p.version == 'INT2075') & (p.policy == 'N3')].set_index('year').loc[2027:]
m = A[('BASE', 'm05', 'N3')]
for col, mine in (('real_gdp', 'real_gdp'), ('export_claim', 'export_claim'), ('price_level', 'price_level'), ('capacity', 'capacity'), ('firm_investment_real', 'firm_investment_real')):
    chk('BM_N3', 'reproduces_plus_fixed_' + col, (p[col] - m[mine]).abs().max(), 1e-6)

for r in list(RUNS.values()) + ['O_N3', 'R30_N3']:
    full = rd(r, 'Kernel_ON_Annual'); k = full.loc[2027:]
    f = rd(r, 'ROW_Funding').loc[2027:]; c = rd(r, 'Credit_Annual').loc[2027:]; e = rd(r, 'External_Finance_Annual').loc[2027:]
    recycled = f.row_fx_recycled.fillna(0) if 'row_fx_recycled' in f else 0 * f.fx_converted
    want = f.row_fx_cash_open - f.row_fx_cash_paid + recycled + (0 if 'row_fx_recycled' in f else f.row_fx_import_received)
    chk(r, 'row_currency_stock_rollforward', (f.row_fx_cash_close - want).abs().max(), 1e-6)
    chk(r, 'row_currency_stock_continuity', (f.row_fx_cash_open - f.row_fx_cash_close.shift()).iloc[1:].abs().max(), 1e-6)
    if 'row_fx_recycled' in f:
        chk(r, 'currency_returned_equals_bank_purchase', (recycled - f.fx_converted).abs().max(), 1e-6)
    chk(r, 'conversion_within_bank_and_stock_capacity', (f.fx_converted - f.fx_capacity).clip(lower=0).max(), 1e-6)
    j = pd.read_csv(R / f'X_{r}' / 'External_Finance_Journal.csv')
    chk(r, 'external_journal_residual', j.residual.abs().max(), 1e-6)
    chk(r, 'export_claim_continuity', (e.opening_export_claim - e.closing_export_claim.shift()).iloc[1:].abs().max(), 1e-6)
    b = pd.read_csv(R / f'X_{r}' / 'Balance_Sheets.csv')
    q = b[(b.sector != 'FIN') & (b.open_liability == 0) & (b.close_liability == 0)]
    chk(r, 'stock_flow_nonFIN_asset_positions', (q.close_asset - q.open_asset - q.flow - q.revaluation).abs().max(), 1e-6)
    g = b.groupby(['year', 'instrument'])[['close_asset', 'close_liability']].sum()
    g = g.loc[g.index.get_level_values(1).isin(['DEP', 'LOAN', 'BOND'])]
    chk(r, 'instrument_assets_equal_liabilities', (g.close_asset - g.close_liability).abs().max(), 1e-6)
    chk(r, 'net_lending_sums_to_zero', sum(full[x].fillna(0) for x in full.columns if x.startswith('NL_')).abs().max(), 1e-6)
    chk(r, 'capital_carry', (k.capital_open - k.capital_close.shift()).abs().max(), 1e-6)
    cap = 580 * k.capacity_technology * k.capacity_disruption * ((k.capital_open - k.b10_damage) / K0) ** .35 * k.capacity_labor_index ** .65
    chk(r, 'capacity_formula', (cap - k.capacity).abs().max(), 1e-6)
    dep = [x for x in full.columns if x.startswith('DEP_')]
    chk(r, 'nonnegative_deposits', max(0.0, -float(full[dep].min().min())), 1e-6)
    chk(r, 'nonnegative_credit', max(0.0, -float(c[['executed_nfc', 'loans_nfc_close', 'arrears_nfc_close']].min().min())), 1e-6)
x = pd.DataFrame(checks); x.to_csv(OUT / 'Checks.csv', index=False, float_format='%.3e')
print(x.result.value_counts().to_dict())
print(x[x.result != 'PASS'].to_string(index=False))
