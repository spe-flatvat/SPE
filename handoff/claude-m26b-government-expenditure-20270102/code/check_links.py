"""check_links.py <runs dir> <out.csv> TAG... : each linked run, each year.

conservation  G_unid outlay formed = sum of all GOV legs carved from it (accrued) + payment accrued to UNID
sizes         each M-26b leg equals its fiscal-2024 share of the run's own fiscal book line
cash          accrued minus paid of the new legs is recorded as unpaid (never silently dropped)"""
import math
import sys

import pandas as pd

import M26B

CARVED = ('gov_social_assistance_cash_identified', 'gov_current_transfer_abroad_identified',
          'other_current_transfers_paid', 'gov_other_outlay_not_purchase_unidentified_payee',
          'm26b_employment_related_benefit_cash')


def main():
    root, target, tags = sys.argv[1], sys.argv[2], sys.argv[3:]
    out = []
    for tag in tags:
        d = f'{root}/X_{tag}'
        ledger = pd.read_csv(f'{d}/ledger.csv')
        src = pd.read_csv(f'{d}/Fiscal_Source_Components.csv')
        kernel = pd.read_csv(f'{d}/Kernel_ON_Annual.csv').set_index('year')
        repaid = pd.read_csv(f'{d}/repayments.csv')
        try:
            reb = pd.read_csv(f'{d}/F_Rebate_Annual.csv')
            rebates = dict(zip(reb.year, reb.rebate_booked.fillna(0.))) if 'rebate_booked' in reb else {}
        except FileNotFoundError:
            rebates = {}
        variant = tag.split('_')[0]
        for year in range(2027, 2056):
            g = ledger[(ledger.year == year) & (ledger.payer == 'GOV')]
            new = g[g['item'].str.startswith('m26b_')]
            carved = g[g['item'].isin(CARVED) | g['item'].str.startswith('m26b_')]
            ext = src[(src.year == year) & (src.scope != 'SOCIAL_SECURITY')]
            ob = ext.other_benefits.sum() - rebates.get(year, 0.)
            oe = ext.other_expense.sum()
            onf = ext.other_nonfinancial.clip(lower=0).sum()
            sizes = []
            capital = new[new['item'].str.contains('capital_transfer|capacct_transfer')].accrued.sum()
            land = new[new['item'].str.startswith('m26b_capacct_land')].accrued.sum()
            if variant in ('LK', 'D1', 'D2', 'S2'):
                sizes.append(capital - oe * M26B.CAPITAL / M26B.OE)
            if variant in ('LK', 'D1', 'D2', 'S3'):
                sizes.append(land - onf)
            if variant in ('LK', 'D1', 'D2', 'S1'):
                sa = g[g['item'] == M26B.SOCIAL].accrued.sum()
                sizes.append(sa - ob * M26B.SA_CASH / M26B.OB)
            if variant == 'D1':
                emp = g[g['item'] == 'm26b_employment_related_benefit_cash'].accrued.sum()
                sizes.append(emp - ob * M26B.EMP / M26B.OB)
            unpaid = math.fsum(new.accrued - new.paid)
            later = math.fsum(repaid[(repaid.origin_year == year) & repaid['item'].str.startswith('m26b_')].paid)
            out.append(dict(case=tag, year=year,
                            conservation_error=carved.accrued.sum() - kernel.loc[year, 'G_unid_outlay'],
                            size_error=max((abs(x) for x in sizes), default=0.), new_legs_accrued=new.accrued.sum(),
                            new_legs_unpaid=unpaid, new_legs_repaid_later=later,
                            unpaid_not_yet_recovered=unpaid - later,
                            unid_paid_share_of_formed=float(g[g['item'] == CARVED[3]].accrued.sum())
                            / float(kernel.loc[year, 'G_unid_outlay'])))
    frame = pd.DataFrame(out)
    frame.to_csv(target, index=False)
    print('rows', len(frame), 'max conservation', float(frame.conservation_error.abs().max()), 'max size',
          float(frame.size_error.max()), 'unpaid total', round(float(frame.new_legs_unpaid.sum()), 4),
          'repaid later', round(float(frame.new_legs_repaid_later.sum()), 4),
          'max |not recovered|', float(frame.unpaid_not_yet_recovered.abs().max()))


if __name__ == '__main__':
    main()
