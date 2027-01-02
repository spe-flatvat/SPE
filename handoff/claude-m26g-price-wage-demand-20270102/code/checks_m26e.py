#!/usr/bin/env python3
"""checks_m26e.py <runs> <m26d runs> <out.csv>: funding-path checks recomputed from the saved CSVs only."""
import csv
import math
import sys
from pathlib import Path

csv.field_size_limit(10**9)
runs, old, out = [Path(a) for a in sys.argv[1:4]]


def read(d, name):
    return list(csv.DictReader(open(d / (name + '.csv'))))


def f(r, k):
    v = r.get(k, '')
    return float(v) if v not in ('', None) else 0.0


rows = []
for d in sorted(runs.glob('X_*')):
    if d.name.startswith('X_OFF'):
        continue
    k = {int(r['year']): r for r in read(d, 'Kernel_ON_Annual')}
    c = {int(r['year']): r for r in read(d, 'Credit_Annual')}
    book = {(int(r['year']), r['sector'], r['instrument']): r for r in read(d, 'Sector_Book')}
    unpaid = {}
    for r in read(d, 'unpaid_lines'):
        key = int(r['year']), r['payer'], r['payee'], r['item']
        unpaid[key] = unpaid.get(key, 0.0) + f(r, 'unpaid')
    m = dict(capex_unpaid_vs_invoice=0.0, non_dividend_fin_unpaid=0.0, draw_over_ceiling=0.0, boj_bank_mirror=0.0,
             loan_balance_vs_draw=0.0, nfc_interest_base=0.0)
    for r in read(d, 'Trade_Invoices'):
        y = int(r['year'])
        if y < 2027 or not r['item'].startswith('capex'):
            continue
        # after the cancelled part is removed, only recognised credit and deferred invoices remain payable
        left = unpaid.get((y, r['payer'], r['payee'], r['item']), 0.0)
        m['capex_unpaid_vs_invoice'] = max(m['capex_unpaid_vs_invoice'],
                                           abs(left - f(r, 'credit') - f(r, 'unidentified_deferral')))
    finliq = bool(k[2030].get('M26E_fin_draw'))
    capped = False
    for y in range(2028, 2056):
        bank = book.get((y, 'BANK', 'BOJLOAN'), {})
        boj = book.get((y, 'BOJ', 'BOJLOAN'), {})
        m['boj_bank_mirror'] = max(m['boj_bank_mirror'], abs(f(bank, 'liability') - f(boj, 'asset')))
        m['loan_balance_vs_draw'] = max(m['loan_balance_vs_draw'], abs(f(bank, 'liability') - f(c[y], 'cb_loan_close')))
        dep = f(book[y - 1, 'BANK', 'DEP'], 'liability')
        m['draw_over_ceiling'] = max(m['draw_over_ceiling'], f(k[y], 'M26E_fin_draw') - 0.10 * dep)
    if finliq and not d.name.startswith(('X_Kp', 'X_Kz')):
        m['non_dividend_fin_unpaid'] = sum(v for key, v in unpaid.items() if key[0] > 2026 and key[1] == 'FIN'
                                           and key[3] != 'profit_linked_dividend')
    for r in read(d, 'Bank_Interest_Invoices'):
        y = int(r['year'])
        if y > 2027 and r['payer'] == 'NFC' and r['kind'] == 'loan':
            m['nfc_interest_base'] = max(m['nfc_interest_base'], abs(f(r, 'stock_open') - f(c[y - 1], 'loans_nfc_close')))
    row = dict(run=d.name[2:], **m)
    row['result'] = 'PASS' if max(m.values()) <= 1e-6 else 'FAIL'
    rows.append(row)
with open(out, 'w', newline='') as h:
    w = csv.DictWriter(h, fieldnames=list(rows[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
print('runs', len(rows), 'pass', sum(r['result'] == 'PASS' for r in rows))
print({key: float('%.3g' % max(r[key] for r in rows)) for key in rows[0] if key not in ('run', 'result')})
for r in rows:
    if r['result'] != 'PASS':
        print(r)
