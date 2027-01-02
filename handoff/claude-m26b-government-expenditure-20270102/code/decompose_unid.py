"""Itemise the government outlay that reaches the UNID sector, for each case and year, from the run's own files.

Identity (checked, not assumed):
  G_unid(kernel) = (OB - F rebate) + OE + ONF+ - subsidies
    (the F free-cash rebate sits in local other_benefits but is paid separately as GOV->HH, so the engine removes it)
    OB/OE = other_benefits / other_expense of central + local; ONF+ = positive part of other_nonfinancial by scope
  paid to UNID  = G_unid - social-assistance cash (to HH) - transfers abroad (to ROW) - clearing transfer leg (to CLR)
The remaining UNID payment is then split with fiscal-2024 item shares (shares.py).

usage: decompose_unid.py <runs dir> <out.csv> TAG...
"""
import sys

import pandas as pd

from shares import gfs_rows

CENTRAL_LOCAL = ('CENTRAL', 'LOCAL')
UNID_ITEM = 'gov_other_outlay_not_purchase_unidentified_payee'


def case(root, tag):
    src = pd.read_csv(f'{root}/X_{tag}/Fiscal_Source_Components.csv')
    up = pd.read_csv(f'{root}/X_{tag}/Government_Upstream.csv').set_index('year')
    kernel = pd.read_csv(f'{root}/X_{tag}/Kernel_ON_Annual.csv').set_index('year')
    ledger = pd.read_csv(f'{root}/X_{tag}/ledger.csv')
    gov = ledger[ledger.payer == 'GOV']

    def paid(year, item, payee=None, column='accrued'):
        m = gov[(gov.year == year) & (gov['item'] == item)]
        if payee:
            m = m[m.payee == payee]
        return float(m[column].sum())

    share = {k: v[0] for k, v in gfs_rows().items()}
    ob_total = share['sa_cash'] + share['sa_kind'] + share['emp_related']
    oe_keys = ('subsidies', 'abroad_foreign', 'abroad_intl', 'rent', 'current_nec', 'capital_nec', 'insurance')
    oe_total = sum(share[k] for k in oe_keys)
    import os
    path = f'{root}/X_{tag}/F_Rebate_Annual.csv'
    rebates = {}
    if os.path.exists(path):
        frame = pd.read_csv(path)
        if 'rebate_booked' in frame:
            rebates = dict(zip(frame.year, frame.rebate_booked.fillna(0.)))
    out = []
    for year in range(2027, 2056):
        rows = src[(src.year == year) & src.scope.isin(CENTRAL_LOCAL)]
        rebate = float(rebates.get(year, 0.))
        ob = float(rows.other_benefits.sum()) - rebate
        oe = float(rows.other_expense.sum())
        onf = float(rows.other_nonfinancial.clip(lower=0).sum())
        subs = float(up.loc[year, 'subsidies'])
        unid = float(kernel.loc[year, 'G_unid_outlay'])
        cash_sa = paid(year, 'gov_social_assistance_cash_identified', 'HH')
        abroad = paid(year, 'gov_current_transfer_abroad_identified', 'ROW')
        clearing = paid(year, 'other_current_transfers_paid', 'CLR')
        to_unid = paid(year, UNID_ITEM, 'UNID')
        item = dict(
            social_assistance_in_kind=ob * share['sa_kind'] / ob_total,
            employment_related_benefit=ob * share['emp_related'] / ob_total,
            social_assistance_cash_index_gap=ob * share['sa_cash'] / ob_total - cash_sa,
            capital_transfer=oe * share['capital_nec'] / oe_total,
            rent=oe * share['rent'] / oe_total,
            insurance=oe * share['insurance'] / oe_total,
            current_transfer_gross_leg=oe * share['current_nec'] / oe_total - clearing,
            abroad_index_gap=oe * (share['abroad_foreign'] + share['abroad_intl']) / oe_total - abroad,
            subsidy_index_gap=oe * share['subsidies'] / oe_total - subs,
            land_and_other_nonfinancial=onf)
        out.append(dict(case=tag, year=year, f_rebate_removed=rebate, other_benefits_cl=ob, other_expense_cl=oe, other_nonfinancial_cl=onf,
                        subsidies_deducted=subs, unid_outlay_formed=unid,
                        identity_formation_error=ob + oe + onf - subs - unid,
                        to_households_social_assistance=cash_sa, to_abroad=abroad, to_clearing=clearing,
                        paid_to_unid=to_unid,
                        identity_payment_error=unid - cash_sa - abroad - clearing - to_unid,
                        paid_to_unid_cash=paid(year, UNID_ITEM, 'UNID', 'paid'),
                        **item, identity_split_error=sum(item.values()) - to_unid))
    return out


def main():
    root, target, tags = sys.argv[1], sys.argv[2], sys.argv[3:]
    frame = pd.DataFrame([r for t in tags for r in case(root, t)])
    frame.to_csv(target, index=False)
    errors = [c for c in frame.columns if c.endswith('_error')]
    print('rows', len(frame), {c: float(frame[c].abs().max()) for c in errors})
    keep = frame[frame.case.isin(tags[:1]) & frame.year.isin([2027, 2030, 2055])]
    print(keep.set_index('year').T.to_string())


if __name__ == '__main__':
    main()
