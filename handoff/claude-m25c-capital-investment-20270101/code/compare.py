"""M-25c annual comparison and checks.
usage: compare.py CHECKS_CODE_DIR RUNS_DIR OUT_DIR
Every run folder X_<variant>_<case> in RUNS_DIR is read.  Baseline = X_OFF_<case> (formal rule, same environment).
Values are taken from the raw outputs; derived items are labelled in Calibration.md.  No interpolation."""
import sys
from pathlib import Path

code, runs, out = map(Path, sys.argv[1:4])
sys.path.insert(0, str(code))
import numpy as np
import pandas as pd
from Checks import collect, read

CASES = ['ZERO_SQ', 'ZERO_F', 'ZERO_N3', 'M05_SQ', 'M05_F', 'M05_N3']
TOL = 1e-6
num = lambda s: pd.to_numeric(s, errors='coerce')


def series(run):
    annual, checks = collect(run)
    d = annual.set_index('year')
    k = read(run, 'Kernel_ON_Annual').loc[2027:]
    p = read(run, 'Investment_Price_Annual').reindex(k.index)
    c = read(run, 'Credit_Annual').reindex(k.index)
    plan = read(run, 'Corporate_Funding_Plan').reindex(k.index)
    bank = read(run, 'Bank_Income_Annual').reindex(k.index)
    fis = pd.read_csv(run / 'Kernel_ON_Fiscal.csv')
    gov = fis[fis.scope.eq('GENERAL_GOVERNMENT')].set_index('year').reindex(k.index)
    q = p.investment_price
    d['government_debt'] = k.gg_debt.combine_first(gov.debt_close) if 'gg_debt' in k else gov.debt_close
    d['capital_open'] = k.b10_capital_open
    d['capital_target'] = k.M25C_target if 'M25C_target' in k else k.research_target_capital
    d['target_minus_capital'] = d.capital_target - (k.M25C_capital_for_gap if 'M25C_capital_for_gap' in k else k.b10_capital_open)
    d['capital_target_supply'] = k.STRUCT_k_supply
    d['capital_target_demand'] = k.STRUCT_k_demand
    d['target_capital_ratio'] = k.STRUCT_ratio
    d['depreciation'] = k.depreciation_real
    d['damage'] = k.b10_damage
    d['repair'] = k.b10_repair
    d['capital_disruption'] = k.capacity_disruption
    d['labor_index'] = k.capacity_labor_index
    d['technology'] = k.capacity_technology
    d['expected_output'] = p.firm_expected_output
    d['expected_sales'] = k.research_expected_sales if 'research_expected_sales' in k else np.nan
    d['return_factor'] = k.research_return_factor if 'research_return_factor' in k else np.nan
    d['lagged_net_return'] = k.research_lagged_return if 'research_lagged_return' in k else np.nan
    d['desired_volume'] = k.research_desired_volume
    d['capital_relative_price'] = k.capital_price / k.defl
    d['operating_return'] = (k.os_nfc + k.os_fin) / (k.b10_capital_open * k.capital_price)
    # wanted / ordered / executed, firm sector, real units
    d['repl_wanted'] = p.firm_real_wanted_replacement
    d['exp_wanted'] = p.firm_real_wanted_expansion
    d['envelope'] = p.b12_real_authorized
    d['envelope_headroom'] = p.b12_real_authorized - p.firm_real_wanted_replacement - p.firm_real_wanted_expansion
    d['repl_financed'] = p.firm_nominal_replacement_order / q
    d['exp_financed'] = p.firm_nominal_expansion_order / q
    d['firm_formation'] = p.firm_real_formation
    d['repl_executed'] = k.capital_firm_replacement_real
    d['exp_executed'] = k.capital_firm_expansion_real
    d['recovery_private_delivered'] = 0.0
    r = run / 'Risk_Events.csv'
    if r.exists():
        risk = read(run, 'Risk_Events').reindex(k.index)
        for col, name in (('private_recon_delivered_real', 'recovery_private_delivered'),
                          ('recovery_actual_repair', 'recovery_repair'), ('recovery_backlog_close', 'recovery_backlog')):
            if col in risk:
                d[name] = num(risk[col])
    d['unmet_funding'] = d.repl_wanted + d.exp_wanted - d.repl_financed - d.exp_financed
    d['unmet_supply'] = d.repl_financed + d.exp_financed - d.firm_formation
    d['replacement_below_depreciation'] = k.capital_replacement_shortfall
    d['total_formation'] = k.capital_formation_gross_real
    d['housing_formation'] = k.capital_housing_real
    d['government_formation'] = k.capital_government_real
    d['total_net_formation'] = k.formation_real - k.depreciation_real
    d['nfc_funds_for_investment'] = p.firm_funds_nfc
    d['funding_gap'] = (d.repl_wanted + d.exp_wanted) * q * p.firm_nfc_share - p.firm_funds_nfc
    d['funding_gap'] = d.funding_gap.clip(lower=0)
    d['nfc_deposit_close'] = plan.deposit_close
    for col in ['demand_nfc', 'approved_nfc', 'executed_nfc', 'rejected', 'principal_nfc', 'loans_nfc_close',
                'arrears_nfc_close', 'new_arrears', 'provision', 'equity_close']:
        d[col] = num(c[col]) if col in c else np.nan
    for col in ['capital_ratio_close', 'capital_headroom_close']:
        d['bank_' + col] = num(bank[col])
    d['bank_liquidity_ratio'] = num(c['liquidity_ratio']) if 'liquidity_ratio' in c else np.nan
    # reason the firm did not expand / could not execute, in the order the formal code applies them
    reason = []
    for y in d.index:
        x = d.loc[y]
        tags = []
        if x.target_minus_capital <= TOL:
            tags.append('TARGET_NOT_ABOVE_CAPITAL')
        if abs(x.envelope_headroom) <= TOL:
            tags.append('ENVELOPE_BINDING')
        if x.unmet_funding > TOL:
            tags.append('FUNDING_SHORT')
        if x.unmet_supply > 1e-3:
            tags.append('SUPPLY_RATIONED')
        reason.append('|'.join(tags) or 'NONE')
    d['reason'] = reason
    # accounting checks added by M-25c
    checks['capital_accumulation'] = (float((k.capital_close - (k.b10_capital_open - k.depreciation_real + k.formation_real
                                             - k.b10_damage + k.b10_repair)).abs().max()), TOL)
    checks['firm_orders_within_wanted'] = (float((d.repl_financed + d.exp_financed - d.repl_wanted - d.exp_wanted).clip(lower=0).max()), TOL)
    checks['firm_orders_within_funds'] = (float(((d.repl_financed + d.exp_financed) * q * p.firm_nfc_share - p.firm_funds_nfc).clip(lower=0).max()), TOL)
    checks['firm_formation_within_orders'] = (float((d.firm_formation - d.repl_financed - d.exp_financed).clip(lower=0).max()), TOL)
    recon_p = num(k.RISK_private_recon_order_nominal) / q if 'RISK_private_recon_order_nominal' in k else 0.0 * q
    checks['ordinary_orders_within_envelope'] = (float((d.repl_wanted + d.exp_wanted - recon_p.fillna(0.0) - d.envelope).clip(lower=0).max()), TOL)
    checks['scope_components_sum'] = (float((k.capital_formation_gross_real - k.capital_housing_real - k.capital_firm_real
                                             - k.capital_government_real - k.capital_npish_real).abs().max()), TOL)
    bs = pd.read_csv(run / 'Balance_Sheets.csv')
    bs = bs[bs.year.isin(d.index)]
    for inst in ['LOAN', 'DEP']:
        g = bs[bs.instrument == inst].groupby('year')[['close_asset', 'close_liability']].sum()
        checks[f'{inst.lower()}_counterparty'] = (float((g.close_asset - g.close_liability).abs().max()), TOL)
    return d.reset_index(), checks


def main():
    out.mkdir(parents=True, exist_ok=True)
    frames, rows = {}, []
    for run in sorted(runs.glob('X_*')):
        variant, case = next((run.name[2:-len(c) - 1], c) for c in CASES if run.name.endswith(c))
        if not (run / 'Kernel_ON_Annual.csv').exists():
            rows.append(dict(variant=variant, case=case, check='run_complete', value=1, limit=0, status='FAIL'))
            continue
        d, checks = series(run)
        frames[variant, case] = d
        for name, (value, limit) in checks.items():
            rows.append(dict(variant=variant, case=case, check=name, value=float(value), limit=limit,
                             status='PASS' if value <= limit else 'FAIL'))
    long = pd.concat([d.assign(variant=v, case=c) for (v, c), d in frames.items()], ignore_index=True)
    long = long[['variant', 'case', 'year'] + [x for x in long.columns if x not in ('variant', 'case', 'year')]]
    long.to_csv(out / 'Annual.csv', index=False, lineterminator='\n')
    pd.DataFrame(rows).to_csv(out / 'Checks.csv', index=False, lineterminator='\n')
    summary = []
    for (v, c), d in frames.items():
        d = d.set_index('year')
        base = frames.get(('OFF', c))
        base = base.set_index('year') if base is not None else None
        s = dict(variant=v, case=c,
                 expansion_years=int((d.exp_wanted > TOL).sum()), expansion_executed_years=int((d.exp_executed > TOL).sum()),
                 expansion_wanted_cum=d.exp_wanted.sum(), expansion_financed_cum=d.exp_financed.sum(),
                 expansion_executed_cum=d.exp_executed.sum(), target_above_capital_years=int((d.target_minus_capital > TOL).sum()),
                 envelope_binding_years=int((d.envelope_headroom.abs() <= TOL).sum()),
                 funding_short_years=int((d.unmet_funding > TOL).sum()), unmet_funding_cum=d.unmet_funding.sum(),
                 unmet_supply_cum=d.unmet_supply.sum(), firm_formation_2027=d.firm_formation.loc[2027],
                 total_net_formation_2027=d.total_net_formation.loc[2027], firm_formation_cum=d.firm_formation.sum(),
                 total_formation_cum=d.total_formation.sum())
        for col in ['capital_close', 'capacity', 'real_gdp', 'household_income', 'consumption_real', 'government_debt',
                    'loans_nfc_close', 'arrears_nfc_close', 'bank_capital_ratio_close', 'desired_over_capacity',
                    'utilization_pct']:
            s[col + '_2055'] = d[col].loc[2055]
        s['real_gdp_cum'] = d.real_gdp.sum()
        s['consumption_cum'] = d.consumption_real.sum()
        if base is not None:
            for col in ['capital_close', 'capacity', 'real_gdp', 'consumption_real', 'government_debt']:
                s[col + '_2055_vs_base'] = d[col].loc[2055] - base[col].loc[2055]
            s['real_gdp_cum_vs_base'] = d.real_gdp.sum() - base.real_gdp.sum()
        summary.append(s)
    pd.DataFrame(summary).to_csv(out / 'Summary.csv', index=False, lineterminator='\n')
    bad = [r for r in rows if r['status'] != 'PASS']
    print('runs', len(frames), 'checks', len(rows), 'fail', len(bad))
    for r in bad[:30]:
        print(r)


main()
