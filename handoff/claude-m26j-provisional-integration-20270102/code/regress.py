#!/usr/bin/env python3
"""Cell-by-cell comparison of two run folders (all CSV files at the top level).  Usage: regress.py <a> <b>"""
import csv, sys
from pathlib import Path

a, b = Path(sys.argv[1]), Path(sys.argv[2])
csv.field_size_limit(10 ** 9)
fa, fb = {p.name for p in a.glob("*.csv")}, {p.name for p in b.glob("*.csv")}
print("files", len(fa), len(fb), "only_a", sorted(fa - fb)[:8], "only_b", sorted(fb - fa)[:8])
same = []; differ = []
for n in sorted(fa & fb):
    if (a / n).read_bytes() == (b / n).read_bytes():
        same.append(n); continue
    ra, rb = list(csv.DictReader(open(a / n))), list(csv.DictReader(open(b / n)))
    ka, kb = set(ra[0]) if ra else set(), set(rb[0]) if rb else set()
    cells = [(i, k, x[k], y[k]) for i, (x, y) in enumerate(zip(ra, rb)) for k in ka & kb if x[k] != y[k]]
    differ.append((n, len(ra), len(rb), len(cells), sorted(ka - kb)[:4], sorted(kb - ka)[:4], cells[:2]))
print("byte_identical", len(same), "different", len(differ))
for d in differ:
    print(d)
