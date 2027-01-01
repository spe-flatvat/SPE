"""Build M-25a comparison tables from official base raw files and research runs.
usage: compare.py CHECKS_CODE_DIR BASE_DIR RUNS_DIR OUT_DIR"""
import sys
from pathlib import Path
code, base, runs, out = map(Path, sys.argv[1:5])
sys.path.insert(0, str(code))
import pandas as pd
from Checks import collect, read

CASES = ['ZERO_SQ', 'ZERO_F', 'ZERO_N3', 'M05_SQ', 'M05_F', 'M05_N3']
VARIANTS = ['BASE', 'V0', 'H', 'N', 'HN', 'H4', 'N5']


def series(run):
    annual, checks = collect(run)
    d = annual.set_index('year')
    k = read(run, 'Kernel_ON_Annual').loc[2027:]
    c = read(run, 'Credit_Annual').reindex(k.index)
    h = read(run, 'HH_Asset_Annual').reindex(k.index)
    p = read(run, 'Corporate_Funding_Plan').reindex(k.index)
    num = lambda s: pd.to_numeric(s, errors='coerce')
    fis = pd.read_csv(run / 'Kernel_ON_Fiscal.csv')
    gov = fis[fis.scope.eq('GENERAL_GOVERNMENT')].set_index('year').reindex(k.index)
    d['government_debt'] = (k.gg_debt.combine_first(gov.debt_close) if 'gg_debt' in k else gov.debt_close)
    for col in ['demand_hh', 'demand_nfc', 'approved_hh', 'approved_nfc', 'executed_hh', 'executed_nfc', 'rejected',
                'principal_hh', 'principal_nfc', 'loans_hh_close', 'loans_nfc_close', 'arrears_hh_close',
                'arrears_nfc_close', 'refi_nfc', 'research_writeoff_nfc', 'capital_ratio', 'liquidity_ratio',
                'equity_close', 'provision']:
        d[col] = num(c[col])
    d['hh_principal_paid_all'] = h.principal_paid
    d['hh_interest_paid'] = h.interest_paid
    d['hh_deposit_close'] = h.deposit_close
    d['nfc_deposit_close'] = p.deposit_close
    d['nfc_self_funds'] = p.investment_self_funds
    d['nfc_planned_investment'] = p.maintenance_demand + p.expansion_demand
    d['nfc_expansion_demand'] = p.expansion_demand
    d['nfc_credit_request_plan'] = p.credit_request
    d['hh_housing_investment_nominal'] = k.HH_housing_inv
    d['mortgage_request'] = k.get('M25A_mortgage_request', 0.0)
    d['mortgage_draw'] = k.get('M25A_mortgage_draw', 0.0)
    return d, checks


rows, checks_rows = [], []
for v in VARIANTS:
    for case in CASES:
        run = base / case if v == 'BASE' else runs / f'X_{v}_{case}'
        if not (run / 'Kernel_ON_Annual.csv').exists():
            continue
        d, checks = series(run)
        d.insert(0, 'policy', case.split('_')[1])
        d.insert(0, 'growth', 0.0 if case.startswith('ZERO') else -0.005)
        d.insert(0, 'case', case)
        d.insert(0, 'variant', v)
        rows.append(d.reset_index())
        for name, (residual, tol) in checks.items():
            checks_rows.append(dict(variant=v, case=case, check=name, residual=float(residual), tolerance=tol,
                                    result='PASS' if abs(residual) <= tol else 'FAIL'))
a = pd.concat(rows, ignore_index=True)
out.mkdir(parents=True, exist_ok=True)
a.to_csv(out / 'Annual_Comparison.csv', index=False)
pd.DataFrame(checks_rows).to_csv(out / 'Checks.csv', index=False)

flows = ['demand_hh', 'demand_nfc', 'approved_hh', 'approved_nfc', 'executed_hh', 'executed_nfc', 'rejected',
         'principal_hh', 'principal_nfc', 'hh_principal_paid_all', 'research_writeoff_nfc', 'firm_investment_real',
         'refi_nfc', 'mortgage_draw']
levels = ['nominal_gdp', 'real_gdp', 'consumption_real', 'household_income', 'firm_investment_real', 'capital_close',
          'government_debt', 'price_level', 'loans_hh_close', 'loans_nfc_close', 'hh_deposit_close',
          'nfc_deposit_close', 'arrears_hh_close', 'arrears_nfc_close', 'capital_ratio', 'liquidity_ratio',
          'equity_close']
summary = []
for (v, case), g in a.groupby(['variant', 'case'], sort=False):
    g = g[g.year >= 2027]
    r = dict(variant=v, case=case, years=len(g))
    r.update({f'{c}_2055': g[c].iloc[-1] for c in levels})
    r.update({f'{c}_sum': g[c].sum() for c in flows})
    r['years_with_nfc_request'] = int((g.demand_nfc > 1e-8).sum())
    r['years_with_hh_request'] = int((g.demand_hh > 1e-8).sum())
    r['years_with_rejection'] = int((g.rejected > 1e-8).sum())
    r['min_capital_ratio'] = g.capital_ratio.min()
    r['min_liquidity_ratio'] = g.liquidity_ratio.min()
    r['max_arrears_nfc'] = g.arrears_nfc_close.max()
    r['nominal_gdp_sum'] = g.nominal_gdp.sum()
    r['real_gdp_sum'] = g.real_gdp.sum()
    r['consumption_real_sum'] = g.consumption_real.sum()
    summary.append(r)
s = pd.DataFrame(summary)
s.to_csv(out / 'Summary.csv', index=False)
print(s[['variant', 'case', 'years', 'real_gdp_2055', 'nominal_gdp_2055', 'demand_hh_sum', 'demand_nfc_sum',
         'rejected_sum', 'loans_hh_close_2055', 'loans_nfc_close_2055', 'firm_investment_real_sum']].round(2).to_string(index=False))
c = pd.DataFrame(checks_rows)
print('checks', c.result.value_counts().to_dict())
if (c.result != 'PASS').any():
    print(c[c.result != 'PASS'].to_string(index=False))
