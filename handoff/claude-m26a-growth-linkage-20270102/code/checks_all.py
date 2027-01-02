#!/usr/bin/env python3
"""checks_all.py <formal code dir> <runs dir> <out.csv>  -- apply the existing Checks.collect (16 checks) to every run."""
import csv
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1])
import Checks  # noqa: E402  (existing acceptance-side check definitions, unchanged)

runs, out = Path(sys.argv[2]), Path(sys.argv[3])
rows = []
for run in sorted(runs.glob('X_*')):
    annual, checks = Checks.collect(run)
    last = int(annual.year.max())
    for name, (value, limit) in checks.items():
        rows.append(dict(run=run.name[2:], last_year=last, check=name, value=float(value), limit=limit,
                         result='PASS' if value <= limit and last == 2055 else 'FAIL'))
with open(out, 'w', newline='') as h:
    w = csv.DictWriter(h, fieldnames=list(rows[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
bad = [r for r in rows if r['result'] != 'PASS']
print('runs', len({r['run'] for r in rows}), 'checks', len(rows), 'fail', len(bad))
for r in bad:
    print(r['run'], r['check'], r['value'], r['last_year'])
