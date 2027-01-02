"""Both sides of UNID by evidence class, per case and year, for the fixed controls; and the check of the netting switch.

usage: classes.py <UNID_Flows_Control.csv> <unid_decomposition.csv> <fixed dir> <runs dir> <m26b dir> <out dir>"""
import sys
from pathlib import Path

import pandas as pd

flows_path, decomp_path, fixed, runs, old, out = [Path(a) for a in sys.argv[1:7]]
SHARE = 2744.3 / 3986.9
P = 'government_{}_unidentified_payer'
CASES = [f'{c}_{g}_{p}' for c in ('DF', 'DFC') for g in ('M05', 'ZERO') for p in ('SQ', 'F', 'N3')]
flows = pd.read_csv(flows_path)
decomp = pd.read_csv(decomp_path)


def legs(d):
    x = pd.read_csv(d / 'ledger.csv')
    x = x[(x.year >= 2027)]
    receipts = x[(x.payer == 'UNID') & (x.payee == 'GOV')].pivot_table(index='year', columns='item', values='accrued', aggfunc='sum')
    outlay = x[(x.payer == 'GOV') & (x.payee == 'UNID')].groupby('year').accrued.sum()
    return receipts.fillna(0.0), outlay


rows = []
for case in CASES:
    r = flows[(flows.case == case)]
    got = r[r.direction == 'UNID->government'].pivot_table(index='year', columns='item', values='accrued', aggfunc='sum').fillna(0.0)
    d = decomp[decomp.case == case].set_index('year')
    ss = r[(r.direction == 'government->UNID') & r.payer.str.startswith('SS')].groupby('year').paid_current.sum()
    for year in range(2027, 2056):
        g, k = got.loc[year], d.loc[year]
        current = g[P.format('other_transfer')] * SHARE + g[P.format('fines')] + g[P.format('insurance')]
        rows.append(dict(
            case=case, year=year,
            in_current_transfer_already_netted=current,
            in_capital_transfer_payer_unknown=g[P.format('other_transfer')] * (1 - SHARE),
            in_sales_payer_unknown=g[P.format('sales')],
            in_unclassified=g['other_revenue_unclassified_payer'],
            out_current_transfer_offsettable=current,
            out_social_assistance_cash_gap=k.social_assistance_cash_index_gap,
            out_social_assistance_in_kind_already_in_demand=k.social_assistance_in_kind,
            out_employment_related_not_adopted=k.employment_related_benefit,
            out_capital_transfer_held=k.capital_transfer,
            out_land_not_adopted=k.land_and_other_nonfinancial,
            out_current_transfer_rest=k.current_transfer_gross_leg - current,
            out_subsidy_abroad_rent_insurance=k.subsidy_index_gap + k.abroad_index_gap + k.rent + k.insurance,
            out_government_to_unid=k.paid_to_unid, out_social_security_to_unid=float(ss.get(year, 0.0)),
            identity_error=(current + (k.current_transfer_gross_leg - current) + k.social_assistance_cash_index_gap
                            + k.social_assistance_in_kind + k.employment_related_benefit + k.capital_transfer
                            + k.land_and_other_nonfinancial + k.subsidy_index_gap + k.abroad_index_gap + k.rent
                            + k.insurance - k.paid_to_unid)))
frame = pd.DataFrame(rows)
frame.to_csv(out / 'UNID_Classes.csv', index=False)
print('class rows', len(frame), 'identity max', frame.identity_error.abs().max(),
      'smallest current rest', frame.out_current_transfer_rest.min())

checks = []
for case in CASES:
    pairs = [('SAIDX+NETCUR vs SAIDX', runs / f'X_J_{case}',
              old / f'S1_{case}' if (old / f'S1_{case}').exists() else runs / f'X_S1_{case}')]
    if (runs / f'X_N1_{case}').exists():
        pairs.append(('NETCUR vs CONTROL', runs / f'X_N1_{case}', fixed / case))
    for label, on, off in pairs:
        (r1, o1), (r0, o0) = legs(on), legs(off)
        removed_in = (r0.sum(axis=1) - r1.sum(axis=1))
        removed_out = o0 - o1
        left = r1.reindex(columns=[P.format('fines'), P.format('insurance')], fill_value=0.0).abs().to_numpy().max()
        kept = (r1[P.format('other_transfer')] / r0[P.format('other_transfer')] - (1 - SHARE)).abs().max()
        sales = (r1[P.format('sales')] / r0[P.format('sales')] - 1).abs().max()
        for year in range(2027, 2056):
            checks.append(dict(comparison=label, case=case, year=year, removed_receipts=removed_in[year],
                               removed_outlay=removed_out[year], difference=removed_in[year] - removed_out[year]))
        print(label, case, 'pair gap max %.5f' % (removed_in - removed_out).abs().max(), 'fines/insurance left %.1e' % left,
              'other kept share err %.1e' % kept, 'sales ratio err %.1e' % sales)
pd.DataFrame(checks).to_csv(out / 'Netting_Checks.csv', index=False)
