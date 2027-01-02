import csv, collections, glob
csv.field_size_limit(10**9)
base = '/dev/shm/m26e/d'
strict = {r['run']: r for r in csv.DictReader(open('repo/handoff/claude-m26d-investment-productivity-20270102/results/Expenditure_GDP_Check_All_Runs.csv'))}
rows = []
for run, r in sorted(strict.items()):
    d = f'{base}/X_{run}'
    cut = collections.defaultdict(float); defer = collections.defaultdict(float); other = collections.defaultdict(float)
    for x in csv.DictReader(open(d + '/Trade_Invoices.csv')):
        if int(x['year']) <= 2026: continue
        v = float(x['identified_unfulfilled']) + float(x['supply_short'])
        kind = 'capex' if x['item'].startswith('capex') else 'purchase'
        if v > 1e-9: cut[(x['payer'], kind)] += v
        u = float(x['unidentified_deferral'])
        if u > 1e-9: defer[(x['payer'], kind)] += u
    for x in csv.DictReader(open(d + '/unpaid_lines.csv')):
        if int(x['year']) <= 2026: continue
        u = float(x['unpaid'] or 0)
        if u > 1e-9 and x['payer'] in ('HH', 'NFC', 'FIN', 'GOV', 'NPISH'): other[x['payer']] += u
    rows.append(dict(run=run, strict_check=r['expenditure_equals_gdp'], undelivered_total=float(r['undelivered_total']),
        **{f'withheld_{s}_{k}': round(cut.get((s, k), 0), 6) for s in ('HH', 'NFC', 'FIN', 'GOV', 'NPISH') for k in ('capex', 'purchase')},
        **{f'deferred_{s}': round(defer.get((s, 'capex'), 0) + defer.get((s, 'purchase'), 0), 6) for s in ('FIN', 'GOV')},
        **{f'unpaid_all_items_{s}': round(other.get(s, 0), 4) for s in ('HH', 'NFC', 'FIN', 'GOV', 'NPISH')}))
with open('FAIL_Classification.csv', 'w', newline='') as h:
    w = csv.DictWriter(h, fieldnames=list(rows[0]), lineterminator='\n'); w.writeheader(); w.writerows(rows)
fails = [r for r in rows if r['strict_check'] == 'FAIL']
print('runs', len(rows), 'fail', len(fails))
for k in rows[0]:
    if k.startswith(('withheld', 'deferred', 'unpaid')):
        print(k, 'fail-runs>0:', sum(r[k] > 1e-6 for r in fails), 'pass-runs>0:', sum(r[k] > 1e-6 for r in rows if r['strict_check'] != 'FAIL'), 'max', max(r[k] for r in rows))
for r in rows:
    if r['run'] in ('B_DF_M05_SQ', 'C_DF_M05_SQ', 'Sb_DF_M05_SQ'):
        print(r)
