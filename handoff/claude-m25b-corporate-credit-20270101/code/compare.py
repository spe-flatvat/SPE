"""Build M-25b tables from the formal raw files and the research runs.
usage: compare.py CHECKS_CODE_DIR BASE_DIR RUNS_DIR GROUPS_DIR OUT_DIR"""
import sys
from pathlib import Path

code, base, runs, groups, out = map(Path, sys.argv[1:6])
sys.path.insert(0, str(code))
import pandas as pd
from Checks import collect, read

CASES = ['ZERO_SQ', 'ZERO_F', 'ZERO_N3', 'M05_SQ', 'M05_F', 'M05_N3']
VARIANTS = ['OFFICIAL', 'BASE', 'V0', 'MAT', 'SPLIT', 'FULL', 'PA', 'SWEEP', 'MILD', 'STRONG', 'NEUTRAL', 'LIFE5', 'LIFE10', 'HARD', 'NET', 'INT', 'NETINT']
GCOLS = ['deposit_close', 'loans_close', 'legacy_close', 'new_cohort_close', 'borrower_limit', 'maturing', 'roll_request',
         'roll_approved', 'swept', 'legacy_repaid', 'legacy_overdue_close', 'instalment_due', 'new_loan',
         'new_principal_repaid', 'inv_plan', 'inv_request', 'inv_refi_request', 'inv_refi_screened', 'inv_new_screened',
         'inv_screened', 'inv_used', 'inv_buffer_drawn', 'inv_invest', 'inv_repay_funds']


def series(run, gfile):
    annual, checks = collect(run)
    d = annual.set_index('year')
    k = read(run, 'Kernel_ON_Annual').loc[2027:]
    c = read(run, 'Credit_Annual').reindex(k.index)
    p = read(run, 'Corporate_Funding_Plan').reindex(k.index)
    num = lambda s: pd.to_numeric(s, errors='coerce')
    fis = pd.read_csv(run / 'Kernel_ON_Fiscal.csv')
    gov = fis[fis.scope.eq('GENERAL_GOVERNMENT')].set_index('year').reindex(k.index)
    d['government_debt'] = (k.gg_debt.combine_first(gov.debt_close) if 'gg_debt' in k else gov.debt_close)
    for col in ['demand_hh', 'demand_nfc', 'approved_hh', 'approved_nfc', 'executed_nfc', 'rejected', 'principal_nfc',
                'loans_hh_close', 'loans_nfc_close', 'arrears_nfc_close', 'research_writeoff_nfc', 'capital_ratio',
                'liquidity_ratio', 'equity_close', 'provision']:
        d[col] = num(c[col])
    d['nfc_deposit_close'] = p.deposit_close
    d['nfc_operating_cash'] = p.operating_cash
    d['nfc_planned_maintenance'] = p.maintenance_demand
    d['nfc_planned_expansion'] = p.expansion_demand
    led = pd.read_csv(run / 'ledger.csv')
    paid = led[(led.payer == 'NFC') & led['item'].str.contains('interest')].groupby('year').paid.sum()
    d['nfc_interest_paid'] = paid.reindex(d.index).fillna(0.)
    bs = pd.read_csv(run / 'Balance_Sheets.csv')
    bs = bs[bs.year.isin(d.index)]
    for inst in ['LOAN', 'DEP']:
        g = bs[bs.instrument == inst].groupby('year')[['close_asset', 'close_liability']].sum()
        checks[f'{inst.lower()}_counterparty'] = (float((g.close_asset - g.close_liability).abs().max()), 1e-6)
    if gfile is not None and gfile.exists():
        g = pd.read_csv(gfile)
        w = g.pivot(index='year', columns='group', values=GCOLS)
        for col in GCOLS:
            for name in w[col].columns:
                d[f'{name}_{col}'] = pd.to_numeric(w[col][name], errors='coerce')
        tot = g.groupby('year')[['deposit_close', 'loans_close']].sum()
        checks['group_deposit_sum'] = (float((tot.deposit_close - d.nfc_deposit_close).abs().max()), 1e-6)
        checks['group_loan_sum'] = (float((tot.loans_close - d.loans_nfc_close).abs().max()), 1e-6)
        checks['group_deposit_nonnegative'] = (float((-g.deposit_close).clip(lower=0).max()), 1e-6)
        gg = g.fillna(0.)
        d['refi_request'] = (gg.roll_request + gg.get('inv_refi_request', 0.)).groupby(gg.year).sum()
        d['refi_approved'] = (gg.roll_approved + gg.get('inv_refi_screened', 0.)).groupby(gg.year).sum()
        d['new_request'] = (gg.inv_request - gg.inv_refi_request).groupby(gg.year).sum() if 'inv_request' in gg else 0.
        d['new_screened'] = gg.inv_new_screened.groupby(gg.year).sum() if 'inv_new_screened' in gg else 0.
        d['legacy_repaid'] = gg.legacy_repaid.groupby(gg.year).sum()
        d['legacy_overdue'] = gg.legacy_overdue_close.groupby(gg.year).sum()
        d['open_adjust_abs'] = gg.groupby('year')[['open_adjust_deposit', 'open_adjust_new_loans', 'open_adjust_legacy']].first().abs().sum(axis=1)
    return d, checks


rows, crows = [], []
for v in VARIANTS:
    for case in CASES:
        # BASE is the local unpatched engine: the control run where it differs from the official files, else the official files
        if v == 'OFFICIAL':
            run = base / case
        elif v == 'BASE':
            run = runs / f'X_CTRL_{case}' if (runs / f'X_CTRL_{case}').exists() else base / case
        else:
            run = runs / f'X_{v}_{case}'
        if not (run / 'Kernel_ON_Annual.csv').exists():
            continue
        d, checks = series(run, None if v in ('OFFICIAL', 'BASE', 'V0') else groups / f'{v}_{case}.csv')
        d.insert(0, 'policy', case.split('_')[1])
        d.insert(0, 'growth', 0.0 if case.startswith('ZERO') else -0.005)
        d.insert(0, 'case', case)
        d.insert(0, 'variant', v)
        rows.append(d.reset_index())
        for name, (residual, tol) in checks.items():
            crows.append(dict(variant=v, case=case, check=name, residual=float(residual), tolerance=tol,
                              result='PASS' if abs(residual) <= tol else 'FAIL'))
a = pd.concat(rows, ignore_index=True)
out.mkdir(parents=True, exist_ok=True)
a.to_csv(out / 'Annual_Comparison.csv', index=False)
c = pd.DataFrame(crows)
c.to_csv(out / 'Checks.csv', index=False)
levels = ['nominal_gdp', 'real_gdp', 'consumption_real', 'household_income', 'firm_investment_real', 'capital_close',
          'government_debt', 'loans_nfc_close', 'nfc_deposit_close', 'D_loans_close', 'S_loans_close',
          'D_deposit_close', 'S_deposit_close', 'D_borrower_limit']
sums = ['nominal_gdp', 'real_gdp', 'consumption_real', 'firm_investment_real', 'demand_nfc', 'approved_nfc',
        'executed_nfc', 'principal_nfc', 'refi_request', 'refi_approved', 'new_request', 'new_screened', 'legacy_repaid',
        'nfc_interest_paid', 'research_writeoff_nfc', 'D_inv_plan', 'D_inv_invest', 'D_inv_buffer_drawn', 'D_new_loan']
summary = []
for (v, case), g in a.groupby(['variant', 'case'], sort=False):
    g = g[g.year >= 2027]
    r = dict(variant=v, case=case, years=len(g), last_year=int(g.year.max()))
    if r['last_year'] < 2055:  # stopped run: no 2055 levels or full-period sums, nothing is interpolated
        summary.append(r)
        continue
    r.update({f'{x}_2055': g[x].iloc[-1] for x in levels if x in g})
    r.update({f'{x}_sum': g[x].sum(min_count=1) for x in sums if x in g})
    r['min_capital_ratio'] = g.capital_ratio.min()
    r['min_liquidity_ratio'] = g.liquidity_ratio.min()
    r['max_arrears_nfc'] = g.arrears_nfc_close.max()
    r['max_legacy_overdue'] = g.legacy_overdue.max() if 'legacy_overdue' in g else float('nan')
    r['D_min_deposit'] = g.D_deposit_close.min() if 'D_deposit_close' in g else float('nan')
    if 'D_inv_request' in g:
        short = g[(g.D_inv_request - g.D_inv_screened) > 1e-8]
        r['years_partial_or_rejected'] = len(short)
        r['first_rationed_year'] = int(short.year.iloc[0]) if len(short) else ''
        cut = g[(g.D_inv_plan - g.D_inv_invest) > 1e-6]
        r['first_investment_cut_year'] = int(cut.year.iloc[0]) if len(cut) else ''
    summary.append(r)
s = pd.DataFrame(summary)
s.to_csv(out / 'Summary.csv', index=False)
print(c.result.value_counts().to_dict(), 'runs', len(s))
if (c.result != 'PASS').any():
    print(c[c.result != 'PASS'].to_string(index=False))
