#!/usr/bin/env python3
"""env_difference.py <build_data.py> <population.csv> <fixed original dir> <rerun dir> <out.csv>: how far a rerun of the
formal v7.0 settings in the substitute environment is from the fixed formal original, indicator by indicator."""
import csv
import math
import sys
from pathlib import Path

src, popcsv, A, B, out = Path(sys.argv[1]).read_text(), *[Path(a) for a in sys.argv[2:6]]
csv.field_size_limit(10**9)
head = src[src.index('YEARS = list'):src.index('data, missing = {}, {}')]
head = head[:head.index('def folder(gen, case)')] if 'def folder(gen, case)' in head else head
POPCSV = popcsv
exec(head)
rows = []
for case in ('ZERO_SQ', 'M05_F'):
    a, b = Run(A / ('DF_' + case)), Run(B / ('X_FORMAL_' + case))
    for s in SPEC:
        worst, year = 0.0, ''
        for y in YEARS:
            x, z = s['fn'](a, y), s['fn'](b, y)
            assert (x is None) == (z is None), (case, s['indicator'], y)
            if x is not None and abs(x - z) > worst:
                worst, year = abs(x - z), y
        rows.append(dict(case='DF_' + case, indicator=s['indicator'], unit=s['unit'], max_absolute_difference=worst, year=year))
with open(out, 'w', newline='') as h:
    w = csv.DictWriter(h, fieldnames=list(rows[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
print([(r['case'], r['indicator'], r['max_absolute_difference']) for r in sorted(rows, key=lambda r: -r['max_absolute_difference'])[:6]])
