"""OFF regression: every CSV common to the new run and the reused original must be identical.
usage: python3 -I offreg.py <new dir> <original dir>"""
import os, sys, csv
csv.field_size_limit(10**9)
new, old = sys.argv[1:3]
names = sorted(set(os.listdir(old)) & set(os.listdir(new)))
names = [n for n in names if n.endswith('.csv')]
bad = []
for n in names:
    a = list(csv.reader(open(os.path.join(new, n))))
    b = list(csv.reader(open(os.path.join(old, n))))
    if a == b:
        continue
    ha, hb = a[0], b[0]
    common = [c for c in hb if c in ha]
    diff = sum(ra[ha.index(c)] != rb[hb.index(c)] for ra, rb in zip(a[1:], b[1:]) for c in common)
    bad.append((n, len(a), len(b), diff, sorted(set(ha) ^ set(hb))[:8]))
print('compared', len(names), 'non-identical', bad if bad else 'none')
