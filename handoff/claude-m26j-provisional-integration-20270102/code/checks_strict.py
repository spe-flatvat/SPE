#!/usr/bin/env python3
"""checks_strict.py <runs> <out.csv> <job files...>: the M-26g strict GDP, delivery, accounting, capital and time-order
checks applied to every X_P_* run.  The check function is read unchanged from compare_m26g.py (same thresholds)."""
import csv
import sys
from pathlib import Path

csv.field_size_limit(10**9)
runs, out = Path(sys.argv[1]), Path(sys.argv[2])
here = Path(__file__).resolve().parent
src = here / 'm26g_compare.py'
if not src.exists():
    src = Path('/home/claude/m26g/code/compare_m26g.py')
GS = src.read_text()
exec(GS[GS.index('def read(d, name):'):GS.index('def series(d):')])
exec(GS[GS.index('def check(d, tag):'):GS.index('SETTINGS = {}')])
SETTINGS = {}
for path in sys.argv[3:]:
    for line in open(path):
        if line.strip():
            tag, _, *kv = line.split()
            SETTINGS[tag] = dict(x.split('=', 1) for x in kv)
rows = [check(d, d.name[2:]) for d in sorted(runs.glob('X_P_*'))]
with open(out, 'w', newline='') as h:
    w = csv.DictWriter(h, fieldnames=list(rows[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
print('runs', len(rows))
for key in ('strict_expenditure_check', 'delivery_basis_check', 'flow_capital_time_checks'):
    print(key, sum(r[key] == 'PASS' for r in rows), '/', len(rows))
