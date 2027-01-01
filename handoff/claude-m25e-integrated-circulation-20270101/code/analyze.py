"""M-25e checks and annual comparison.
usage: analyze.py CHECKS_CODE_DIR RUNS_DIR OUT_DIR [ORIGINAL_BASE_DIR]
Run folders X_<variant>_<case>.  Variants O / OC are the formal rule with every research switch unset (complex risk /
calm).  Raw accepted values only: nothing is interpolated; a stopped run keeps only its accepted years."""
import hashlib
import sys
from pathlib import Path

code, runs, out = map(Path, sys.argv[1:4])
orig = Path(sys.argv[4]) if len(sys.argv) > 4 else None
sys.path.insert(0, str(code))
import numpy as np
import pandas as pd
from Checks import collect, read

CASES = ['ZERO_SQ', 'ZERO_F', 'ZERO_N3', 'M05_SQ', 'M05_F', 'M05_N3']
TOL = 1e-6
CALM = ('OC', 'V6C')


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
        checks['rent_share_follows_dwelling_stock'] = (
            mx(k.m25e_rent_share - s0 * k.m25e_H_open / k.m25e_H_open.iloc[0] * 580.0 / prev), 1e-9)
    return d.reset_index(), checks


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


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
    # default-OFF identity against the official originals, byte for byte
    off = []
    if orig is not None:
        for c in CASES:
            run = runs / ('X_O_' + c)
            if not (orig / c).is_dir() or not run.is_dir():
                continue
            names = sorted(p.name for p in (orig / c).glob('*.csv'))
            diff = [n for n in names if not (run / n).exists() or sha(run / n) != sha(orig / c / n)]
            extra = sorted(p.name for p in run.glob('*.csv') if p.name not in names)
            off.append(dict(case=c, original_files=len(names), different=len(diff), extra=len(extra),
                            different_names=';'.join(diff), status='PASS' if not diff and not extra else 'DIFF'))
        pd.DataFrame(off).to_csv(out / 'Off_Identity.csv', index=False, lineterminator='\n')
    long = pd.concat([d.assign(variant=v, case=c) for (v, c), d in frames.items()], ignore_index=True)
    long = long[['variant', 'case', 'year'] + [x for x in long.columns if x not in ('variant', 'case', 'year')]]
    long.to_csv(out / 'Annual.csv', index=False, lineterminator='\n')
    pd.DataFrame(rows).to_csv(out / 'Checks.csv', index=False, lineterminator='\n')

    flows = ['real_gdp', 'consumption_real', 'household_income_real', 'saving_real', 'firm_investment_real',
             'housing_investment_real', 'government_investment_real', 'total_formation_real']
    stocks = ['government_debt', 'capital_close', 'loans_hh_close', 'hh_deposit_close']
    summary = []
    for (v, c), d in frames.items():
        d = d.set_index('year')
        base = frames.get(('OC' if v in CALM else 'O', c))
        s = dict(variant=v, case=c, condition='calm' if v in CALM else 'complex', last_accepted_year=int(d.index.max()))
        full = int(d.index.max()) == 2055
        for col in flows:
            s[col + '_cum'] = d[col].sum() if full else np.nan
        for col in stocks + ['real_gdp', 'capacity']:
            s[col + '_2055'] = d[col].loc[2055] if full else np.nan
        s['bank_capital_ratio_min'] = d.bank_capital_ratio.min()
        s['bank_liquidity_ratio_min'] = d.bank_liquidity_ratio.min()
        s['arrears_hh_max'] = d.arrears_hh_close.max()
        s['rejected_max'] = d.rejected.max()
        if base is not None and full:
            b = base.set_index('year')
            for col in flows:
                s[col + '_cum_vs_formal'] = d[col].sum() - b[col].sum()
            for col in stocks + ['real_gdp']:
                s[col + '_2055_vs_formal'] = d[col].loc[2055] - b[col].loc[2055]
            s['real_gdp_max_abs_annual_vs_formal'] = (d.real_gdp - b.real_gdp).abs().max()
        summary.append(s)
    pd.DataFrame(summary).to_csv(out / 'Summary.csv', index=False, lineterminator='\n')

    # policy differences against SQ, and the loss from the compound risk (calm minus complex)
    vs_sq, crisis = [], []
    for v in sorted({v for v, _ in frames}):
        for g in ('ZERO', 'M05'):
            base = frames.get((v, g + '_SQ'))
            for policy in ('F', 'N3'):
                d = frames.get((v, g + '_' + policy))
                if d is None or base is None or d.year.max() != 2055 or base.year.max() != 2055:
                    continue
                r = dict(variant=v, growth=g, policy=policy)
                for col in flows:
                    r[col + '_cum_vs_SQ'] = d[col].sum() - base[col].sum()
                r['government_debt_2055_vs_SQ'] = (d.set_index('year').government_debt.loc[2055]
                                                   - base.set_index('year').government_debt.loc[2055])
                vs_sq.append(r)
    for calm, comp in (('OC', 'O'), ('V6C', 'V6')):
        for c in CASES:
            a, b = frames.get((calm, c)), frames.get((comp, c))
            if a is None or b is None or a.year.max() != 2055 or b.year.max() != 2055:
                continue
            r = dict(variant='formal' if calm == 'OC' else 'candidate', case=c)
            for col in ('real_gdp', 'consumption_real', 'firm_investment_real', 'housing_investment_real'):
                r[col + '_loss_cum'] = a[col].sum() - b[col].sum()
            r['disaster_damage_cum'] = b.disaster_damage.sum()
            r['government_debt_2055_increase'] = (b.set_index('year').government_debt.loc[2055]
                                                  - a.set_index('year').government_debt.loc[2055])
            crisis.append(r)
    pd.DataFrame(vs_sq).to_csv(out / 'Versus_SQ.csv', index=False, lineterminator='\n')
    pd.DataFrame(crisis).to_csv(out / 'Crisis_Loss.csv', index=False, lineterminator='\n')
    bad = [r for r in rows if r['status'] != 'PASS']
    print('runs', len(frames), 'checks', len(rows), 'not_pass', len(bad))
    for r in bad[:40]:
        print(r)
    for r in off:
        print(r['case'], r['status'], r['original_files'], r['different'], r['extra'])


main()
