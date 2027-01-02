"""UNID deposit roll-forward from each run's own files: open + receipts - payments = close.

usage: unid_balance.py <runs dir> <out.csv> TAG..."""
import sys

import pandas as pd


def case(root, tag):
    ledger = pd.read_csv(f'{root}/X_{tag}/ledger.csv')
    sheet = pd.read_csv(f'{root}/X_{tag}/Balance_Sheets.csv')
    dep = sheet[(sheet.sector == 'UNID') & (sheet.instrument == 'DEP')].set_index('year')
    repay = pd.read_csv(f'{root}/X_{tag}/repayments.csv')
    out = []
    for year in range(2027, 2056):
        y = ledger[ledger.year == year]
        r = repay[repay.year == year]
        receipts = y[y.payee == 'UNID']
        payments = y[y.payer == 'UNID']
        old_in = float(r[r.payee == 'UNID'].paid.sum())
        old_out = float(r[r.payer == 'UNID'].paid.sum())
        row = dict(case=tag, year=year, deposit_open=float(dep.loc[year, 'open_asset']),
                   accrued_to_unid=float(receipts.accrued.sum()), paid_to_unid=float(receipts.paid.sum()),
                   old_unpaid_received=old_in, paid_by_unid=float(payments.paid.sum()), old_unpaid_paid=old_out,
                   deposit_close=float(dep.loc[year, 'close_asset']))
        row['other_movement'] = (row['deposit_close'] - row['deposit_open'] - row['paid_to_unid'] - old_in
                                 + row['paid_by_unid'] + old_out)
        out.append(row)
    return out


def main():
    root, target, tags = sys.argv[1], sys.argv[2], sys.argv[3:]
    frame = pd.DataFrame([r for t in tags for r in case(root, t)])
    frame.to_csv(target, index=False)
    print('rows', len(frame), 'max |other movement|', float(frame.other_movement.abs().max()))
    first = frame[frame.case == tags[0]]
    print(first.iloc[[0, 3, -1]].T.to_string())


if __name__ == '__main__':
    main()
