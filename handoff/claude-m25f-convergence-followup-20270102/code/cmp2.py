"""cmp2.py FIXED_RAW RUNS prefix_new:prefix_fixed case... : per-file byte equality and numeric differences."""
import csv, hashlib, io, sys, math
from pathlib import Path
csv.field_size_limit(10**9)
fixed, runs, pre = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
def num(v):
    try: return float(v)
    except ValueError: return None
for case in sys.argv[4:]:
    a = fixed / ('DF_' + case); b = runs / ('X_' + pre + case)
    names = sorted(p.name for p in a.glob('*.csv')); new = sorted(p.name for p in b.glob('*.csv'))
    diff, worst = [], []
    for n in names:
        if n not in new or (a/n).read_bytes() == (b/n).read_bytes(): continue
        diff.append(n)
        x = list(csv.reader(open(a/n))); y = list(csv.reader(open(b/n)))
        if x[0] != y[0] or len(x) != len(y): worst.append((math.inf, n, 'shape %d/%d' % (len(x), len(y)))); continue
        m, where = 0., ''
        for i in range(1, len(x)):
            for j, (u, v) in enumerate(zip(x[i], y[i])):
                if u == v: continue
                p, q = num(u), num(v)
                if p is None or q is None: where = where or 'text %s r%d' % (x[0][j], i); m = max(m, -0.0); continue
                d = abs(p - q)
                if d > m: m, where = d, '%s r%d %s->%s' % (x[0][j], i, u[:14], v[:14])
        worst.append((m, n, where))
    worst.sort(reverse=True)
    print(case, 'fixed', len(names), 'new', len(new), 'different', len(diff), 'missing', len(set(names)-set(new)), 'extra', sorted(set(new)-set(names)))
    for w in worst[:12]: print('    %.3g %s %s' % w)
