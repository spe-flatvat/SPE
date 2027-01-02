#!/usr/bin/env python3
"""cmp.py run=reference ...: every CSV of each run compared byte for byte with the reference folder."""
import sys
from pathlib import Path

for pair in sys.argv[1:]:
    a, b = (Path(x) for x in pair.split('='))
    x = {p.name: p.read_bytes() for p in a.glob('*.csv')}
    y = {p.name: p.read_bytes() for p in b.glob('*.csv')}
    same = [n for n in x if n in y and x[n] == y[n]]
    print(a.name, b.name, 'files', len(x), len(y), 'same', len(same), 'differ', sorted(n for n in x if n in y and x[n] != y[n])[:6],
          'only_a', sorted(set(x) - set(y)), 'only_b', sorted(set(y) - set(x)))
