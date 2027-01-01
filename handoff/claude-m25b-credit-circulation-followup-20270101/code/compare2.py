"""M-25b follow-up tables and checks.
usage: compare2.py CHECKS_CODE_DIR OLD_M25B_RAW_DIR RUNS_DIR GROUPS_DIR OLD_GROUPS_DIR OUT_DIR"""
import sys
from pathlib import Path

code, oldraw, runs, groups, oldgroups, out = map(Path, sys.argv[1:7])
sys.path.insert(0, str(code))
import pandas as pd
from Checks import collect, read

CASES = ['ZERO_SQ', 'ZERO_F', 'ZERO_N3', 'M05_SQ', 'M05_F', 'M05_N3']
OLD = ['FULL', 'NET', 'INT']                       # fixed M-25b originals (commit 716a6dcb), re-used, not recomputed
NEW = ['TAG', 'B', 'GF', 'RS', 'WC', 'INTEG', 'NETINTMX', 'EXT3', 'EXT10', 'DY5', 'DY20', 'DYOFF', 'LEV4', 'LEV8',
       'CAP3', 'CAP7', 'MILD', 'STRONG']
GSUM = ['new_loan', 'new_principal_repaid', 'legacy_repaid', 'roll_approved', 'new_refi', 'new_working_capital',
        'new_investment', 'dividend', 'net_interest', 'reschedule_shortfall', 'reschedule_approved', 'legacy_to_overdue',
        'written_off_prior_year', 'own_money_principal', 'executed_refi_on_principal', 'distributable_next',
        'arrears_close', 'modified_balance', 'deposit_close', 'loans_close', 'inv_plan', 'inv_invest', 'inv_wc_request',
        'inv_wc_screened', 'inv_refi_request', 'inv_refi_screened', 'inv_request', 'inv_screened', 'inv_used']
GLEVEL = ['deposit_close', 'loans_close', 'cash_flow', 'net_interest', 'dividend', 'arrears_close', 'modified_balance',
          'inv_invest', 'new_refi', 'new_working_capital', 'reschedule_approved', 'distributable_next']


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
    for col in ['demand_nfc', 'approved_nfc', 'executed_nfc', 'rejected', 'principal_nfc', 'loans_hh_close',
                'loans_nfc_close', 'arrears_nfc_close', 'new_arrears', 'provision', 'research_writeoff_nfc', 'refi_nfc',
                'rescheduled_not_due_nfc', 'capital_ratio', 'liquidity_ratio', 'equity_close']:
        d[col] = num(c[col]) if col in c else float('nan')
    d['nfc_deposit_close'] = p.deposit_close
    d['nfc_operating_cash'] = p.operating_cash
    d['nfc_planned_maintenance'] = p.maintenance_demand
    d['nfc_planned_expansion'] = p.expansion_demand
    dr = read(run, 'Dividend_Rule_Annual').reindex(k.index)
    d['nfc_dividend_declared'] = num(dr.div_declared)
    d['nfc_dividend_withheld'] = num(dr.research_covenant_withheld)
    d['nfc_dividend_before_covenant'] = d.nfc_dividend_declared + d.nfc_dividend_withheld
    it = read(run, 'Iterations') if False else None
    bs = pd.read_csv(run / 'Balance_Sheets.csv')
    bs = bs[bs.year.isin(d.index)]
    for inst in ['LOAN', 'DEP']:
        g = bs[bs.instrument == inst].groupby('year')[['close_asset', 'close_liability']].sum()
        checks[f'{inst.lower()}_counterparty'] = (float((g.close_asset - g.close_liability).abs().max()), 1e-6)
    ledger = None
    if gfile is not None and gfile.exists():
        g = pd.read_csv(gfile)
        new_mode = 'new_refi' in g
        for col in GSUM:
            if col in g:
                d[col if col not in d else 'g_' + col] = num(g[col]).groupby(g.year).sum(min_count=1)
        for name, part in g.groupby('group'):
            part = part.set_index('year')
            for col in GLEVEL:
                if col in part:
                    d[f'{name}_{col}'] = num(part[col])
        tot = g.groupby('year')[['deposit_close', 'loans_close']].sum()
        years = tot.index
        checks['group_deposit_sum'] = (float((tot.deposit_close - d.nfc_deposit_close.loc[years]).abs().max()), 1e-6)
        checks['group_loan_sum'] = (float((tot.loans_close - d.loans_nfc_close.loc[years]).abs().max()), 1e-6)
        checks['group_deposit_nonnegative'] = (float((-g.deposit_close).clip(lower=0).max()), 1e-6)
        if new_mode:
            # auxiliary gross loan ledger: opening + gross new - cash repayment = closing; write-offs sit between years
            l = g[['year', 'group', 'loans_open', 'written_off_prior_year', 'new_investment', 'new_working_capital',
                   'new_refi', 'roll_approved', 'legacy_repaid', 'new_principal_repaid', 'reschedule_approved',
                   'legacy_to_overdue', 'arrears_close', 'modified_balance', 'loans_close']].copy()
            l['new_total'] = g.new_loan
            l['residual'] = l.loans_open + l.new_total - l.legacy_repaid - l.new_principal_repaid - l.loans_close
            prev = l.groupby('group').loans_close.shift()
            l['carry_residual'] = prev - l.written_off_prior_year - l.loans_open
            ledger = l
            checks['loan_ledger_identity'] = (float(l.residual.abs().max()), 1e-6)
            checks['loan_ledger_carry_forward'] = (float(l.carry_residual.iloc[:].abs().max(skipna=True)), 1e-6)
            checks['loan_use_split'] = (float((g.new_loan - g.new_investment - g.new_working_capital - g.new_refi)
                                              .abs().max()), 1e-6)
            checks['investment_not_above_plan'] = (float((g.inv_invest - g.inv_plan).clip(lower=0).max()), 1e-6)
            checks['refi_not_above_own_repayment'] = (float((g.executed_refi_on_principal
                                                             - g.new_principal_repaid.clip(lower=0))
                                                            .clip(lower=0).max()), 1e-6)
            checks['distributable_nonnegative'] = (float((-g.distributable_next).clip(lower=0).max()), 1e-6)
            restricted = (g.arrears_close > 1e-8) | (g.modified_balance > 1e-6)
            checks['no_distribution_in_arrears_or_modified'] = (float(g.distributable_next[restricted].abs().max())
                                                                if restricted.any() else 0., 1e-8)
            checks['reschedule_not_above_shortfall'] = (float((g.reschedule_approved - g.reschedule_shortfall)
                                                              .clip(lower=0).max()), 1e-6)
            if 'STRICT' in gfile.stem or gfile.stem.split('_')[0] not in ('TAG', 'GF', 'RS', 'WC', 'NETINTMX'):
                cap = g.groupby('year').distributable_next.sum().shift()
                over = (d.nfc_dividend_declared.loc[cap.index] - cap).clip(lower=0)
                checks['dividend_within_prior_distributable'] = (float(over.iloc[1:].max()), 1e-6)
    return d, checks, ledger


rows, crows, ledgers = [], [], []
for v in ['OFFICIAL_ENGINE_V0'] + OLD + NEW:
    for case in CASES:
        if v == 'OFFICIAL_ENGINE_V0':
            run, gfile = runs / f'X_V0_{case}', None
        elif v in OLD:
            run, gfile = oldraw / f'{v}_{case}', oldgroups / f'{v}_{case}.csv'
        else:
            run, gfile = runs / f'X_{v}_{case}', groups / f'{v}_{case}.csv'
        if not (run / 'Kernel_ON_Annual.csv').exists():
            continue
        d, checks, ledger = series(run, gfile)
        name = 'V0' if v == 'OFFICIAL_ENGINE_V0' else v
        d.insert(0, 'policy', case.split('_')[1])
        d.insert(0, 'growth', 0.0 if case.startswith('ZERO') else -0.005)
        d.insert(0, 'case', case)
        d.insert(0, 'variant', name)
        rows.append(d.reset_index())
        if ledger is not None:
            ledger.insert(0, 'case', case)
            ledger.insert(0, 'variant', name)
            ledgers.append(ledger)
        for check, (residual, tol) in checks.items():
            crows.append(dict(variant=name, case=case, check=check, residual=float(residual), tolerance=tol,
                              result='PASS' if abs(residual) <= tol else 'FAIL'))
a = pd.concat(rows, ignore_index=True)
out.mkdir(parents=True, exist_ok=True)
a.to_csv(out / 'Annual_Comparison.csv', index=False)
c = pd.DataFrame(crows)
c.to_csv(out / 'Checks.csv', index=False)
pd.concat(ledgers, ignore_index=True).to_csv(out / 'Loan_Ledger.csv', index=False)
LEVELS = ['nominal_gdp', 'real_gdp', 'consumption_real', 'household_income', 'firm_investment_real', 'capital_close',
          'government_debt', 'loans_nfc_close', 'nfc_deposit_close', 'D_loans_close', 'D_deposit_close',
          'S_deposit_close', 'D_arrears_close', 'equity_close']
SUMS = ['real_gdp', 'consumption_real', 'firm_investment_real', 'demand_nfc', 'approved_nfc', 'principal_nfc',
        'new_refi', 'new_working_capital', 'new_investment', 'nfc_dividend_declared', 'nfc_dividend_withheld',
        'reschedule_approved', 'research_writeoff_nfc', 'refi_nfc', 'inv_wc_request', 'inv_wc_screened',
        'inv_plan', 'inv_invest']
summary = []
for (v, case), g in a.groupby(['variant', 'case'], sort=False):
    g = g[g.year >= 2027]
    r = dict(variant=v, case=case, years=len(g), last_year=int(g.year.max()))
    if r['last_year'] < 2055:
        summary.append(r)
        continue
    r.update({f'{x}_2055': g[x].iloc[-1] for x in LEVELS if x in g})
    r.update({f'{x}_sum': g[x].sum(min_count=1) for x in SUMS if x in g})
    r['min_capital_ratio'] = g.capital_ratio.min()
    r['min_liquidity_ratio'] = g.liquidity_ratio.min()
    r['max_arrears_nfc'] = g.arrears_nfc_close.max()
    growth = g.real_gdp.pct_change()
    r['worst_real_gdp_growth'] = growth.min()
    r['worst_real_gdp_growth_year'] = int(g.year.loc[growth.idxmin()])
    if 'D_inv_invest' in g and 'inv_plan' in g:
        cut = g[(g.inv_plan - g.inv_invest) > 1e-6]
        r['first_investment_cut_year'] = int(cut.year.iloc[0]) if len(cut) else ''
    if 'reschedule_approved' in g:
        ok = g[g.reschedule_approved.fillna(0) > 1e-8]
        r['first_reschedule_year'] = int(ok.year.iloc[0]) if len(ok) else ''
    summary.append(r)
s = pd.DataFrame(summary)
s.to_csv(out / 'Summary.csv', index=False)
print(c.result.value_counts().to_dict(), 'runs', len(s))
if (c.result != 'PASS').any():
    print(c[c.result != 'PASS'].groupby(['check', 'variant']).residual.max().to_string())
