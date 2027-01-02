#!/usr/bin/env python3
"""offcmp.py <runs dir> <fixed dir> <run=case>...  Byte comparison of run CSVs with the fixed originals."""
import hashlib
import sys
from pathlib import Path

runs, fixed = Path(sys.argv[1]), Path(sys.argv[2])
total = bad = 0
for pair in sys.argv[3:]:
    run, case = pair.split('=')
    a, b = runs / ('X_' + run), fixed / ('X_' + case)
    names = sorted({p.name for p in a.glob('*.csv')} | {p.name for p in b.glob('*.csv')})
    miss = [n for n in names if not ((a / n).exists() and (b / n).exists())]
    diff = [n for n in names if n not in miss and (a / n).read_bytes() != (b / n).read_bytes()]
    total += len(names)
    bad += len(miss) + len(diff)
    print(case, 'files', len(names), 'missing', miss, 'diff', diff)
print('TOTAL', total, 'mismatch', bad)
