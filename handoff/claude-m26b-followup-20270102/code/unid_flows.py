"""Two-sided tracking of every flow between government (GOV, SS_*) and UNID, by item and year, from each run's files.

usage: unid_flows.py <runs dir> <out.csv> TAG...      (reads <runs dir>/<TAG>/)
Columns: accrued, paid in the year, new unpaid, old unpaid repaid, unpaid at open and close; noncash bookings separately.
Check: new unpaid by line = accrued - paid, and unpaid_lines agrees with the ledger."""
import sys

import pandas as pd


def government(x):
    return x == 'GOV' or x == 'SS' or x.startswith('SS_')


def involved(frame):
    return frame[[(p == 'UNID' and government(q)) or (q == 'UNID' and government(p))
                  for p, q in zip(frame.payer, frame.payee)]]


def case(root, tag):
    key = ['payer', 'payee', 'item']
    ledger = involved(pd.read_csv(f'{root}/{tag}/ledger.csv')).groupby(key + ['year'])[['accrued', 'paid']].sum()
    repay = involved(pd.read_csv(f'{root}/{tag}/repayments.csv'))
    repay = repay.groupby(key + ['year'])['paid'].sum() if len(repay) else {}
    noncash = involved(pd.read_csv(f'{root}/{tag}/noncash.csv'))
    noncash = noncash.groupby(key + ['year'])['amount'].sum()
    out, worst, negative = [], 0.0, 0.0
    lines = sorted({k[:3] for k in ledger.index} | {k[:3] for k in noncash.index})
    for payer, payee, item in lines:
        balance = 0.0
        for year in range(2026, 2056):
            k = (payer, payee, item, year)
            accrued, paid = (float(ledger.loc[k, 'accrued']), float(ledger.loc[k, 'paid'])) if k in ledger.index else (0.0, 0.0)
            old = float(repay.get(k, 0.0)) if len(repay) else 0.0
            booked = float(noncash.get(k, 0.0))
            opening = balance
            balance = opening + accrued - paid - old
            negative = min(negative, balance)
            if year >= 2027 and (accrued or paid or old or booked or opening):
                out.append(dict(case=tag, year=year, direction='government->UNID' if payee == 'UNID' else 'UNID->government',
                                payer=payer, payee=payee, item=item, accrued=accrued, paid_current=paid,
                                new_unpaid=accrued - paid, old_repaid=old, unpaid_open=opening, unpaid_close=balance,
                                noncash=booked))
    raw = involved(pd.read_csv(f'{root}/{tag}/unpaid_lines.csv'))
    for r in raw.itertuples():
        k = (r.payer, r.payee, r.item, r.year)
        made = float(ledger.loc[k, 'accrued'] - ledger.loc[k, 'paid'])
        worst = max(worst, abs(made - (r.unpaid)))
    return out, worst, negative


def main():
    root, target, tags = sys.argv[1], sys.argv[2], sys.argv[3:]
    rows, worst, negative = [], 0.0, 0.0
    for tag in tags:
        r, w, n = case(root, tag)
        rows += r
        worst, negative = max(worst, w), min(negative, n)
    pd.DataFrame(rows).to_csv(target, index=False)
    print('rows', len(rows), 'unpaid_lines vs ledger max', worst, 'most negative balance', negative)


if __name__ == '__main__':
    main()
