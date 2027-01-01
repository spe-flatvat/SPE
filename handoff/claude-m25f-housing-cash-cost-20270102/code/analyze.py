#!/usr/bin/env python3
"""M-25f follow-up (m25-i042) checks and annual comparison (self-check, not an independent review).
usage: analyze.py CHECKS_CODE_DIR RUNS_DIR OUT_DIR
RUNS_DIR: new runs plus the fixed raw outputs of SP / SPC (i039 control, commit c77d209), reused and not rerun.
DW = owner-dwelling cash costs connected, DF = cash flows only (rule keeps prior income), DX = without the
financial service charge.  C suffix = calm."""
import sys
from pathlib import Path

code, runs, out = map(Path, sys.argv[1:4])
sys.path.insert(0, str(code))
import numpy as np
import pandas as pd
from Checks import collect, read

CASES = ['ZERO_SQ', 'ZERO_F', 'ZERO_N3', 'M05_SQ', 'M05_F', 'M05_N3']
TOL = 1e-6
CALM = ('SPC', 'DWC', 'DFC', 'DXC')


def split_name(name):
    for c in CASES:
        if name.endswith('_' + c):
            return name[2:-len(c) - 1], c
    raise ValueError(name)


def series(run):
    annual, checks = collect(run)
    d = annual.set_index('year')
    full = read(run, 'Kernel_ON_Annual')
    k = full.loc[2027:]
    c = read(run, 'Credit_Annual').reindex(k.index)
    h = read(run, 'HH_Asset_Annual').reindex(k.index)
    bank = read(run, 'Bank_Income_Annual').reindex(k.index)
    p = read(run, 'Investment_Price_Annual').reindex(k.index)
    fis = pd.read_csv(run / 'Kernel_ON_Fiscal.csv')
    gov = fis[fis.scope.eq('GENERAL_GOVERNMENT')].set_index('year').reindex(k.index)

    def col(name, default=0.0):
        return pd.to_numeric(k[name], errors='coerce').fillna(default) if name in k else pd.Series(default, index=k.index)

    d['household_income_real'] = k.HH_disposable / k.defl
    d['consumption_real'] = k.HH_consumption / k.defl
    d['market_consumption_in_price'] = k.HH_market_consumption / k.defl
    d['owner_service_real'] = k.owner_service / k.defl
    d['saving_real'] = k.HH_saving / k.defl
    d['government_debt'] = gov.debt_close
    d['housing_investment_real'] = k.capital_housing_real
    d['firm_investment_real'] = k.capital_firm_real
    d['government_investment_real'] = k.capital_government_real
    d['npish_investment_real'] = k.capital_npish_real
    d['total_formation_real'] = k.formation_real
    d['disaster_damage'] = k.b10_damage
    d['repair'] = k.b10_repair
    d['investment_quote'] = p.investment_price
    d['firm_wanted_real'] = (p.firm_real_wanted_replacement + p.firm_real_wanted_expansion)
    d['firm_financed_real'] = p.firm_real_financed
    d['housing_desired_nominal'] = k.HH_I_desired
    d['housing_financed_nominal'] = k.HH_I_financed
    d['demand_hh'] = c.demand_hh
    d['approved_hh'] = c.approved_hh
    d['executed_hh'] = c.executed_hh
    d['mortgage_draw'] = col('M25A_mortgage_draw')
    d['loans_hh_close'] = k.LOAN_L_HH
    d['loans_nfc_close'] = c.loans_nfc_close
    d['new_cohort_principal_hh'] = c.principal_hh
    d['legacy_repayment_hh'] = k.HH_repay
    d['interest_due_hh'] = h.interest_due
    d['interest_paid_hh'] = h.interest_paid
    d['hh_deposit_close'] = h.deposit_close
    d['debt_service_ratio'] = (h.interest_paid + k.HH_repay + c.principal_hh) / k.HH_disposable
    d['arrears_hh_close'] = c.arrears_hh_close
    d['arrears_nfc_close'] = c.arrears_nfc_close
    d['rejected'] = c.rejected
    d['bank_capital_ratio'] = bank.capital_ratio_close
    d['bank_liquidity_ratio'] = c.liquidity_ratio
    for a in 'BNHG':
        for item in ('open', 'dep', 'damage', 'invest', 'repair', 'close'):
            if 'm25e_%s_%s' % (a, item) in k:
                d['asset_%s_%s' % (a, item)] = k['m25e_%s_%s' % (a, item)]
    d['market_output_ex_dwelling_service'] = k.real_gdp - d.owner_service_real
    d['nominal_gdp'] = k.real_gdp * k.defl
    d['mortgage_request'] = col('M25A_mortgage_request')
    d['hh_net_debt'] = d.loans_hh_close - d.hh_deposit_close
    d['hh_principal_total'] = k.HH_repay + c.principal_hh
    d['dwelling_net_investment'] = col('m25e_H_close') - col('m25e_H_open')
    d['hh_recon_order_nominal'] = col('RISK_hh_recon_order_nominal')
    risk = None
    if (run / 'Risk_Events.csv').exists():
        risk = read(run, 'Risk_Events').reindex(k.index)
    for name, source in (('recon_hh_delivered', 'hh_recon_delivered_real'), ('recon_private_delivered', 'private_recon_delivered_real'),
                         ('recon_public_delivered', 'public_recon_delivered_real'), ('recon_hh_share', 'hh_recon_share'),
                         ('recon_private_planned', 'private_recon_funded_plan_real'), ('recon_repair_actual', 'recovery_actual_repair'),
                         ('recon_backlog_close', 'recovery_backlog_close')):
        d[name] = pd.to_numeric(risk[source], errors='coerce').fillna(0.0) if risk is not None and source in risk else 0.0
    d['recon_firm_delivered'] = d.recon_private_delivered - d.recon_hh_delivered
    for name in ('m25e_rent_share', 'b10_m25e_capacity_market', 'b10_m25e_capacity_housing', 'b10_m25e_capacity_formal'):
        if name in k:
            d[name.replace('b10_', '')] = k[name]

    def mx(s):
        return float(pd.Series(s).abs().max())

    loans_prev = d.loans_hh_close.shift()
    loans_prev.iloc[0] = float(full.LOAN_L_HH.loc[2026])
    checks['hh_loan_rollforward'] = (mx(d.loans_hh_close - (loans_prev + d.executed_hh - d.new_cohort_principal_hh
                                                            - d.legacy_repayment_hh)), TOL)
    checks['executed_within_approval_within_demand'] = (
        float(max((d.executed_hh - d.approved_hh).max(), (d.approved_hh - d.demand_hh).max(), 0.0)), TOL)
    checks['mortgage_within_executed'] = (float(max((d.mortgage_draw - d.executed_hh).max(), 0.0)), TOL)
    t = pd.read_csv(run / 'Transactions.csv')
    capex = t[t.payer.eq('HH') & t['item'].str.startswith('capex_purchase')].groupby('year').amount_nominal_trn.sum()
    order_h = d.hh_recon_order_nominal
    if order_h.abs().max() > 0:
        order_p = pd.to_numeric(risk.private_recon_order_nominal, errors='coerce').fillna(0.0)
        total = order_h + order_p
        checks['owner_recon_split_matches_share'] = (mx(order_h - d.recon_hh_share * total), 1e-9)
        checks['owner_recon_share_in_range'] = (float(max(-d.recon_hh_share.min(), d.recon_hh_share.max() - 1, 0.0)), 0.0)
        checks['owner_recon_within_housing_order'] = (float(max((order_h - d.housing_desired_nominal).max(), 0.0)), TOL)
        checks['owner_recon_delivery_within_housing_purchase'] = (float(max((d.recon_hh_delivered - d.housing_investment_real).max(), 0.0)), TOL)
        frac = (order_h / d.housing_desired_nominal.replace(0, np.nan)).fillna(0.0)
        checks['owner_recon_delivery_pro_rata'] = (mx(d.recon_hh_delivered - d.housing_investment_real * frac), TOL)
        if mx(d.mortgage_request) > 0:
            theta = d.mortgage_request / (d.housing_desired_nominal - order_h)
            checks['no_mortgage_on_reconstruction'] = (mx(theta - 0.65), 1e-9)
    checks['recon_delivery_parts_nonnegative'] = (float(max((-d.recon_firm_delivered).max(), (-d.recon_hh_delivered).max(), 0.0)), TOL)
    if 'm25e_H_invest' in k:
        checks['dwelling_flow_excludes_owner_recon'] = (mx(k.m25e_H_invest - (k.capital_housing_real - d.recon_hh_delivered)), TOL)
        checks['business_flow_excludes_firm_recon'] = (mx(k.m25e_B_invest - (k.capital_firm_real - d.recon_firm_delivered)), TOL)
    checks['housing_cash_equals_purchase'] = (mx(capex.reindex(k.index).fillna(0) - k.HH_housing_inv), TOL)
    checks['nonnegative_arrears'] = (float(max((-d.arrears_hh_close).max(), (-d.arrears_nfc_close).max(), 0.0)), TOL)
    bs = pd.read_csv(run / 'Balance_Sheets.csv')
    bs = bs[bs.year.isin(k.index)]
    for inst in ['LOAN', 'DEP']:
        g = bs[bs.instrument == inst].groupby('year')[['close_asset', 'close_liability']].sum()
        checks[inst.lower() + '_counterparty'] = (mx(g.close_asset - g.close_liability), TOL)
    sectors = [x[3:] for x in k.columns if x.startswith('NL_') and 'dNW_' + x[3:] in k]
    checks['sector_net_lending_equals_wealth_change'] = (max(mx(k['NL_' + s] - k['dNW_' + s]) for s in sectors), TOL)
    checks['net_lending_sums_to_zero'] = (mx(sum(k['NL_' + s] for s in sectors)), TOL)
    checks['consumption_is_market_plus_dwelling_service_once'] = (
        mx(k.HH_consumption - k.HH_market_consumption - k.owner_service), TOL)
    checks['saving_is_income_minus_consumption'] = (mx(k.HH_saving - (k.HH_disposable - k.HH_consumption)), TOL)
    if 'm25e_B_close' in k:
        opens = sum(k['m25e_%s_open' % a] for a in 'BNHG')
        closes = sum(k['m25e_%s_close' % a] for a in 'BNHG')
        checks['asset_roll_by_class'] = (max(mx(
            k['m25e_%s_close' % a] - (k['m25e_%s_open' % a] - k['m25e_%s_dep' % a] - k['m25e_%s_damage' % a]
                                      + k['m25e_%s_invest' % a] + k['m25e_%s_repair' % a])) for a in 'BNHG'), TOL)
        checks['asset_sum_equals_consolidated'] = (max(mx(opens - k.capital_open), mx(closes - k.capital_close)), TOL)
        checks['asset_investment_equals_formation'] = (
            mx(sum(k['m25e_%s_invest' % a] for a in 'BNHG') - k.formation_real), TOL)
        checks['asset_depreciation_equals_total'] = (
            mx(sum(k['m25e_%s_dep' % a] for a in 'BNHG') - k.depreciation_real), TOL)
        checks['asset_carry'] = (max(mx((k['m25e_%s_open' % a] - k['m25e_%s_close' % a].shift()).iloc[1:])
                                     for a in 'BNHG'), TOL)
        checks['assets_positive'] = (float(max(0.0, -min(k['m25e_%s_close' % a].min() for a in 'BNHG'))), TOL)
        checks['capacity_is_market_plus_dwellings'] = (
            mx(k.capacity - k.b10_m25e_capacity_market - k.b10_m25e_capacity_housing), TOL)
        prev = full.real_gdp.shift().loc[k.index]
        s0 = float(k.m25e_rent_share.iloc[0] * prev.iloc[0] / 580.0)
        if run.name.startswith('X_V2R_'):   # diagnostic: dwelling services not linked to the dwelling stock
            checks['rent_share_held_at_opening'] = (mx(k.m25e_rent_share - k.m25e_rent_share.iloc[0]), 1e-9)
        else:
            checks['rent_share_follows_dwelling_stock'] = (
                mx(k.m25e_rent_share - s0 * k.m25e_H_open / k.m25e_H_open.iloc[0] * 580.0 / prev), 1e-9)

    # ---- m25-i039 columns and checks -------------------------------------------------------------
    def kc(name, fallback=None):
        return pd.to_numeric(k[name], errors='coerce') if name in k else fallback

    inc = kc('M25F_imputed_os_increment', pd.Series(0.0, index=k.index))
    d['imputed_os_increment_real'] = inc / k.defl
    d['disposable_total_real'] = kc('M25F_HH_disposable_total', k.HH_disposable) / k.defl
    d['saving_total_real'] = kc('M25F_HH_saving_total', k.HH_saving) / k.defl
    d['owner_os_real'] = k.owner_os / k.defl
    d['cash_income_real'] = k.HH_native_cash_current / k.defl
    d['permanent_cash_income_real'] = k.HH_native_permanent / k.defl
    d['market_propensity'] = k.HH_native_target / k.HH_native_permanent
    d['money_target_real'] = k.HH_native_target / k.defl
    d['desired_market_real'] = k.HH_C_desired / k.defl
    d['rationed_market_real'] = k.RAT_unrealised_C_hh / k.defl
    d['rationed_firm_investment_real'] = k.RAT_unrealised_I_firm / k.defl
    d['ration_scale'] = k.RAT_scale
    d['total_consumption_real'] = k.HH_consumption / k.defl
    d['market_consumption_money_real'] = k.HH_market_consumption / k.defl
    d['private_credit_close'] = d.loans_hh_close + d.loans_nfc_close

    t_all = pd.read_csv(run / 'Transactions.csv')
    os_paid = t_all[t_all['item'].eq('gross_os_hh_mixed_and_imputed_rent')].groupby('year').amount_nominal_trn.sum()
    checks['owner_cash_transfer_excludes_imputed_income'] = (
        mx(os_paid.reindex(k.index) - (k.os_hh + k.HH_cfc - k.owner_os - k.owner_cfc)), TOL)
    checks['expenditure_side_equals_gdp'] = (mx(k.gdp_expenditure_side - k.gdp_nominal), TOL)
    # cash-delivery basis: gdp_expenditure_side is recorded before orders that could not be paid for and delivered
    undelivered = col('cash_delivery_unpaid_domestic_orders')
    checks['expenditure_net_of_undelivered_orders_equals_gdp'] = (mx(k.gdp_expenditure_side - undelivered - k.gdp_nominal), TOL)
    d['undelivered_domestic_orders'] = undelivered
    checks['operating_surplus_parts_sum'] = (mx(k.os_total - k.os_hh - k.os_nfc - k.os_fin), TOL)
    rent_base = k.owner_service / k.gdp_nominal
    checks['imputed_rent_equals_share_times_gdp'] = (mx(rent_base - k.m25e_rent_share), TOL)
    if True:
        checks['market_propensity_constant'] = (mx(k.HH_native_target - k.ALIGN_apc_market * k.HH_native_permanent), TOL)
    if True:
        os0 = 23.472 / 32.486
        share = k.owner_os / k.os_hh
        checks['owner_cash_split_at_base_ratio'] = (mx(share - share.iloc[0]), 1e-9)
        checks['increment_equals_base_split_times_stock'] = (
            mx(inc - k.owner_os * (k.M25F_stock_multiplier - 1.0)), TOL)
        checks['total_income_and_saving_two_sided'] = (
            mx(k.M25F_HH_saving_total - (k.M25F_HH_disposable_total - k.HH_consumption)), TOL)
        checks['increment_has_counterpart_in_nfc_surplus'] = (
            mx((k.M25F_HH_disposable_total - k.HH_disposable) - (k.os_nfc - k.M25F_os_nfc_after)), TOL)
        s_ratio = k.m25e_rent_share / k.M25F_stock_multiplier
        checks['multiplier_matches_rent_share'] = (mx(s_ratio - s_ratio.iloc[0]), 1e-9)
    # ---- m25-i042 columns and checks -------------------------------------------------------------
    share_all = (58.4627 - 51.0551) / 58.4627
    share_fisim = (5.2220 - 1.3649) / 58.4627
    kind = split_name(run.name)[0].rstrip('C')
    share = dict(SP=(0.0, 0.0), DW=(share_fisim, share_all - share_fisim), DF=(share_fisim, share_all - share_fisim),
                 DX=(0.0, share_all - share_fisim))[kind]
    fisim = kc('M25H_owner_cost_fisim', pd.Series(0.0, index=k.index))
    other = kc('M25H_owner_cost_other', pd.Series(0.0, index=k.index))
    cost = fisim + other
    checks['owner_cost_equals_public_share_of_rent'] = (
        max(mx(fisim - share[0] * k.owner_service), mx(other - share[1] * k.owner_service)), TOL)
    led = pd.read_csv(run / 'ledger.csv')
    led = led[led['item'].str.startswith('owner_dwelling') & led.year.isin(k.index)]
    accrued = led.groupby('year').accrued.sum().reindex(k.index).fillna(0.0)
    paid = led.groupby('year').paid.sum().reindex(k.index).fillna(0.0)
    checks['owner_cost_ledger_matches_accounts'] = (mx(accrued - cost), TOL)
    checks['owner_cost_paid_in_full'] = (mx(accrued - paid), TOL)
    checks['owner_cost_flows_from_households_to_producer_only'] = (
        float((~(led.payer.eq('HH') & led.payee.eq('NFC'))).sum()), 0.0)
    implied = k.owner_service - k.owner_os - k.owner_cfc - inc
    d['owner_cost_real'] = cost / k.defl
    d['owner_cost_nominal'] = cost
    d['owner_cost_fisim_nominal'] = fisim
    d['owner_cost_implied_by_accounts_nominal'] = implied
    d['owner_cost_gap_nominal'] = implied - cost
    d['cash_after_costs_real'] = k.HH_cash_resource / k.defl
    d['nfc_deposit_close'] = k.DEP_NFC
    d['government_tax'] = gov.tax
    d['government_primary_balance'] = gov.pb
    d['net_lending_hh'] = k.NL_HH
    d['net_lending_nfc'] = k.NL_NFC
    d['net_lending_gov'] = k.NL_GOV
    d['hh_unmet'] = col('HH_native_unmet')
    return d.reset_index(), checks




def main():
    out.mkdir(parents=True, exist_ok=True)
    frames, rows = {}, []
    for run in sorted(runs.glob('X_*')):
        variant, case = split_name(run.name)
        if not (run / 'Kernel_ON_Annual.csv').exists():
            rows.append(dict(variant=variant, case=case, check='run_complete', value=1, limit=0, status='FAIL'))
            continue
        d, checks = series(run)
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

    flows = ['real_gdp', 'market_consumption_money_real', 'owner_service_real', 'total_consumption_real',
             'household_income_real', 'disposable_total_real', 'cash_income_real', 'saving_real', 'saving_total_real',
             'housing_investment_real', 'firm_investment_real', 'government_investment_real', 'total_formation_real',
             'money_target_real', 'desired_market_real', 'rationed_market_real', 'rationed_firm_investment_real',
             'nominal_gdp', 'market_output_ex_dwelling_service', 'imputed_os_increment_real', 'executed_hh',
             'owner_cost_real', 'owner_cost_nominal', 'owner_cost_gap_nominal', 'government_tax',
             'government_primary_balance', 'net_lending_hh', 'net_lending_nfc', 'net_lending_gov']
    stocks = ['government_debt', 'loans_hh_close', 'loans_nfc_close', 'private_credit_close', 'hh_deposit_close',
              'capital_close', 'nfc_deposit_close']
    at2055 = ['real_gdp', 'capacity', 'market_consumption_money_real', 'owner_service_real', 'total_consumption_real',
              'household_income_real', 'disposable_total_real', 'cash_income_real', 'saving_real', 'saving_total_real',
              'housing_investment_real', 'firm_investment_real', 'market_propensity', 'ration_scale']
    summary = []
    for (v, c), d in frames.items():
        d = d.set_index('year')
        full = int(d.index.max()) == 2055
        s = dict(variant=v, case=c, condition='calm' if v in CALM else 'complex', last_accepted_year=int(d.index.max()))
        for col in flows:
            s[col + '_cum'] = d[col].sum() if full else np.nan
        for col in list(dict.fromkeys(stocks + at2055)):
            s[col + '_2055'] = d[col].loc[2055] if full else np.nan
        s['bank_capital_ratio_min'] = d.bank_capital_ratio.min()
        s['bank_liquidity_ratio_min'] = d.bank_liquidity_ratio.min()
        s['arrears_hh_max'] = d.arrears_hh_close.max()
        s['hh_unmet_max'] = d.hh_unmet.max()
        s['arrears_nfc_max'] = d.arrears_nfc_close.max()
        s['rejected_total'] = d.rejected.sum()
        summary.append(s)
    pd.DataFrame(summary).to_csv(out / 'Summary.csv', index=False, lineterminator='\n')

    vs_sq = []
    for v in sorted({v for v, _ in frames}):
        for g in ('ZERO', 'M05'):
            base = frames.get((v, g + '_SQ'))
            for policy in ('F', 'N3'):
                d = frames.get((v, g + '_' + policy))
                if d is None or base is None or d.year.max() != 2055 or base.year.max() != 2055:
                    continue
                a, b = d.set_index('year'), base.set_index('year')
                r = dict(variant=v, growth=g, policy=policy)
                for col in flows:
                    r[col + '_cum_vs_SQ'] = a[col].sum() - b[col].sum()
                for col in stocks + ['real_gdp', 'market_consumption_money_real']:
                    r[col + '_2055_vs_SQ'] = a[col].loc[2055] - b[col].loc[2055]
                vs_sq.append(r)
    pd.DataFrame(vs_sq).to_csv(out / 'Versus_SQ.csv', index=False, lineterminator='\n')
    bad = [r for r in rows if r['status'] != 'PASS']
    print('runs', len(frames), 'checks', len(rows), 'not_pass', len(bad))
    for r in bad[:40]:
        print(r)


main()
