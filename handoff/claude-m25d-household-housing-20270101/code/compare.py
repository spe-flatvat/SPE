"""M-25d annual comparison and checks.
usage: compare.py CHECKS_CODE_DIR RUNS_DIR OUT_DIR
Run folders X_<variant>_<case>.  Baseline = X_OFF_<case> (formal rule, same environment).  Raw values only, no interpolation.
Derived items (dwelling ledger, stock-implied rent, legacy housing share) are diagnostics and feed nothing back."""
import os
import sys
from pathlib import Path

code, runs, out = map(Path, sys.argv[1:4])
sys.path.insert(0, str(code))
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
from Checks import collect, read
import M25D

CASES = ['ZERO_SQ', 'ZERO_F', 'ZERO_N3', 'M05_SQ', 'M05_F', 'M05_N3']
TOL = 1e-6
LEGACY_OPEN = 414.3465
BOJ_HOUSING_FY2024 = 216.6          # private financial institutions' housing loans (display split only)
THETA = {'T40': .4, 'T64': .64, 'T86': .86}


def series(run, variant):
    annual, checks = collect(run)
    d = annual.set_index('year')
    k = read(run, 'Kernel_ON_Annual').loc[2027:]
    p = read(run, 'Investment_Price_Annual').reindex(k.index)
    c = read(run, 'Credit_Annual').reindex(k.index)
    h = read(run, 'HH_Asset_Annual').reindex(k.index)
    bank = read(run, 'Bank_Income_Annual').reindex(k.index)
    fis = pd.read_csv(run / 'Kernel_ON_Fiscal.csv')
    gov = fis[fis.scope.eq('GENERAL_GOVERNMENT')].set_index('year').reindex(k.index)
    quote = p.investment_price
    research = 'M25D_desired_real' in k

    def col(name, default=0.0):
        return pd.to_numeric(k[name], errors='coerce').fillna(default) if name in k else pd.Series(default, index=k.index)

    # dwelling ledger: the module's own formula, applied to every run from its accepted rows
    delta = float(os.getenv('SPE_M25D_DELTA', '') or 0.056)
    if variant in ('DL047', 'DL066'):
        delta = 0.047 if variant == 'DL047' else 0.066
    stock, opens, closes, deps, dmg, rep = M25D.H0, [], [], [], [], []
    for y in k.index:
        share = stock / k.b10_capital_open[y]
        a, b = share * k.b10_damage[y], share * k.b10_repair[y]
        close = stock * (1 - delta) + k.capital_housing_real[y] - a + b
        opens.append(stock); closes.append(close); deps.append(delta * stock); dmg.append(a); rep.append(b)
        stock = close
    d['households_thousand'] = [M25D.households(y) for y in k.index]
    d['dwelling_stock_open'] = opens
    d['dwelling_depreciation'] = deps
    d['dwelling_damage'] = dmg
    d['dwelling_repair'] = rep
    d['dwelling_stock_close'] = closes
    d['dwelling_target_stock'] = col('M25D_target_stock', np.nan)
    d['dwelling_surplus_rate'] = col('M25D_surplus_rate', np.nan)
    d['investment_quote'] = quote
    d['capital_relative_price'] = quote / k.defl
    d['housing_desired_real'] = k.M25D_desired_real if research else k.HH_I_desired / quote
    d['housing_financed_real'] = k.HH_I_financed / quote
    d['housing_executed_real'] = k.capital_housing_real
    d['housing_renewal_real'] = np.minimum(d.housing_executed_real, d.dwelling_depreciation)
    d['housing_expansion_real'] = d.housing_executed_real - d.housing_renewal_real
    d['housing_unfinanced_real'] = d.housing_desired_real - d.housing_financed_real
    d['housing_unsupplied_real'] = d.housing_financed_real - d.housing_executed_real
    d['housing_paid_nominal'] = k.HH_housing_inv
    d['household_income_real'] = k.HH_disposable / k.defl
    d['consumption_nominal'] = k.HH_consumption
    d['saving_nominal'] = k.HH_saving
    d['owner_imputed_rent_model'] = k.owner_service
    d['owner_imputed_rent_stock_implied'] = (k.owner_service.loc[2027] * (d.dwelling_stock_open / M25D.H0)
                                             * (quote / quote.loc[2027]))
    d['hh_deposit_close'] = h.deposit_close
    d['interest_due'] = h.interest_due
    d['interest_paid'] = h.interest_paid
    d['demand_hh'] = c.demand_hh
    d['approved_hh'] = c.approved_hh
    d['executed_hh'] = c.executed_hh
    d['mortgage_request'] = col('M25A_mortgage_request')
    d['mortgage_draw'] = col('M25A_mortgage_draw')
    d['loans_hh_close'] = k.LOAN_L_HH
    d['new_cohort_principal_paid'] = c.principal_hh
    d['new_cohort_balance'] = (c.executed_hh - c.principal_hh).cumsum()
    d['legacy_balance'] = d.loans_hh_close - d.new_cohort_balance
    d['legacy_repayment'] = k.HH_repay
    d['legacy_housing_display'] = d.legacy_balance * BOJ_HOUSING_FY2024 / LEGACY_OPEN
    d['legacy_other_display'] = d.legacy_balance - d.legacy_housing_display
    d['debt_service_ratio'] = (d.interest_paid + d.legacy_repayment + d.new_cohort_principal_paid) / k.HH_disposable
    d['arrears_hh_close'] = c.arrears_hh_close
    d['bank_capital_ratio'] = bank.capital_ratio_close
    d['bank_liquidity_ratio'] = c.liquidity_ratio
    d['loans_nfc_close'] = c.loans_nfc_close
    d['government_debt'] = gov.debt_close
    d['capital_close'] = k.capital_close
    d['total_net_formation'] = k.formation_real - k.depreciation_real
    d['government_formation'] = k.capital_government_real
    d['npish_formation'] = k.capital_npish_real

    def mx(s):
        return float(s.fillna(0.0).max())

    theta = float(THETA.get(variant, 0.8))
    loan_prev = d.loans_hh_close.shift()
    loan_prev.iloc[0] = LEGACY_OPEN
    checks['hh_loan_rollforward'] = (float((d.loans_hh_close - (loan_prev + d.executed_hh - d.new_cohort_principal_paid
                                                               - d.legacy_repayment)).abs().max()), TOL)
    checks['mortgage_within_request'] = (mx(d.mortgage_draw - d.mortgage_request), TOL)
    checks['mortgage_within_share_of_paid'] = (mx(d.mortgage_draw - theta * d.housing_paid_nominal), TOL)
    checks['executed_within_approval_and_demand'] = (max(mx(d.executed_hh - d.approved_hh), mx(d.approved_hh - d.demand_hh)), TOL)
    checks['housing_financed_within_desired'] = (mx(d.housing_financed_real - d.housing_desired_real), TOL)
    checks['housing_executed_within_financed'] = (mx(-d.housing_unsupplied_real), TOL)
    t = pd.read_csv(run / 'Transactions.csv')
    capex = t[t.payer.eq('HH') & t['item'].str.startswith('capex_purchase')].groupby('year').amount_nominal_trn.sum()
    checks['housing_cash_equals_purchase'] = (float((capex.reindex(k.index).fillna(0) - d.housing_paid_nominal).abs().max()), TOL)
    checks['hh_interest_paid_equals_due'] = (float((d.interest_paid - d.interest_due).abs().max()), TOL)
    checks['nonnegative_arrears_and_legacy'] = (max(mx(-d.arrears_hh_close), mx(-d.legacy_balance), mx(-d.new_cohort_balance)), TOL)
    bs = pd.read_csv(run / 'Balance_Sheets.csv')
    bs = bs[bs.year.isin(k.index)]
    for inst in ['LOAN', 'DEP']:
        g = bs[bs.instrument == inst].groupby('year')[['close_asset', 'close_liability']].sum()
        checks[f'{inst.lower()}_counterparty'] = (float((g.close_asset - g.close_liability).abs().max()), TOL)
    if research:
        checks['dwelling_ledger_recompute'] = (float((k.M25D_stock_open - d.dwelling_stock_open).abs().max()), TOL)
    return d.reset_index(), checks


def main():
    out.mkdir(parents=True, exist_ok=True)
    frames, rows = {}, []
    for run in sorted(runs.glob('X_*')):
        variant, case = next((run.name[2:-len(c) - 1], c) for c in CASES if run.name.endswith(c))
        if not (run / 'Kernel_ON_Annual.csv').exists():
            rows.append(dict(variant=variant, case=case, check='run_complete', value=1, limit=0, status='FAIL'))
            continue
        d, checks = series(run, variant)
        frames[variant, case] = d
        last = int(d.year.max())
        rows.append(dict(variant=variant, case=case, check='all_years_accepted_2027_2055', value=last, limit=2055,
                         status='PASS' if last == 2055 else 'STOP'))
        for name, (value, limit) in checks.items():
            rows.append(dict(variant=variant, case=case, check=name, value=float(value), limit=limit,
                             status='PASS' if value <= limit else 'FAIL'))
    long = pd.concat([d.assign(variant=v, case=c) for (v, c), d in frames.items()], ignore_index=True)
    long = long[['variant', 'case', 'year'] + [x for x in long.columns if x not in ('variant', 'case', 'year')]]
    long.to_csv(out / 'Annual.csv', index=False, lineterminator='\n')
    pd.DataFrame(rows).to_csv(out / 'Checks.csv', index=False, lineterminator='\n')
    summary, gap = [], []
    for (v, c), d in frames.items():
        d = d.set_index('year')
        calm = v in ('CALM', 'CHD', 'CHB')
        base = frames.get(('CALM' if calm else 'OFF', c))
        base = base.set_index('year') if base is not None else None
        last = int(d.index.max())
        full = last == 2055
        s = dict(variant=v, case=c, last_accepted_year=last)
        for y in (2027, 2055):
            for col in ['housing_desired_real', 'housing_executed_real', 'dwelling_stock_close', 'loans_hh_close',
                        'legacy_balance', 'new_cohort_balance', 'hh_deposit_close', 'debt_service_ratio', 'real_gdp',
                        'consumption_real', 'household_income', 'government_debt', 'capital_close', 'total_net_formation',
                        'firm_investment_real']:
                s[f'{col}_{y}'] = d[col].loc[y] if y in d.index else np.nan
        for col in ['housing_desired_real', 'housing_executed_real', 'housing_unfinanced_real', 'housing_unsupplied_real',
                    'mortgage_request', 'mortgage_draw', 'demand_hh', 'executed_hh', 'real_gdp', 'consumption_real',
                    'firm_investment_real']:
            s[col + '_cum'] = d[col].sum() if full else np.nan
        s['arrears_hh_max'] = d.arrears_hh_close.max()
        s['bank_capital_ratio_min'] = d.bank_capital_ratio.min()
        s['bank_liquidity_ratio_min'] = d.bank_liquidity_ratio.min()
        for col in ['real_gdp', 'consumption_real', 'loans_hh_close', 'dwelling_stock_close']:
            s[col + '_last_vs_base'] = d[col].loc[last] - base[col].loc[last] if base is not None else np.nan
        if base is not None and full:
            for col in ['dwelling_stock_close', 'loans_hh_close', 'hh_deposit_close', 'real_gdp', 'consumption_real',
                        'government_debt', 'capital_close']:
                s[col + '_2055_vs_base'] = d[col].loc[2055] - base[col].loc[2055]
            s['real_gdp_cum_vs_base'] = d.real_gdp.sum() - base.real_gdp.sum()
            s['consumption_cum_vs_base'] = d.consumption_real.sum() - base.consumption_real.sum()
        summary.append(s)
        # i024: 2027 total net formation split into household dwellings and everything else
        y = d.loc[2027]
        gap.append(dict(variant=v, case=c, total_net_formation=y.total_net_formation,
                        total_depreciation=y.depreciation_real, household_dwelling_formation=y.housing_executed_real,
                        dwelling_depreciation_common_rate=None, dwelling_depreciation_dwelling_rate=y.dwelling_depreciation,
                        dwelling_stock_open=y.dwelling_stock_open))
    g = pd.DataFrame(gap)
    g['dwelling_depreciation_common_rate'] = 0.0734790496342681 * g.dwelling_stock_open
    g['dwelling_net_common_rate'] = g.household_dwelling_formation - g.dwelling_depreciation_common_rate
    g['dwelling_net_dwelling_rate'] = g.household_dwelling_formation - g.dwelling_depreciation_dwelling_rate
    g['other_assets_net'] = g.total_net_formation - g.dwelling_net_common_rate
    g.to_csv(out / 'NetFormation_2027.csv', index=False, lineterminator='\n')
    pd.DataFrame(summary).to_csv(out / 'Summary.csv', index=False, lineterminator='\n')
    bad = [r for r in rows if r['status'] != 'PASS']
    
    print('runs', len(frames), 'checks', len(rows), 'fail', len(bad))
    for r in bad[:40]:
        print(r)


main()
