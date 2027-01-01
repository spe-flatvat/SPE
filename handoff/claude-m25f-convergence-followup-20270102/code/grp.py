"""grp.py FIXED_DIR NEW_DIR file...: compare sums grouped by all text columns (rows of near zero amounts may appear or vanish)."""
import csv, sys, collections
csv.field_size_limit(10**9)
def num(v):
    try: return float(v)
    except ValueError: return None
def load(p):
    rows = list(csv.reader(open(p))); head, body = rows[0], rows[1:]
    isnum = [all(num(r[j]) is not None or r[j] == '' for r in body) for j in range(len(head))]
    return head, body, isnum
for n in sys.argv[3:]:
    h, a, na = load(sys.argv[1] + '/' + n); h2, b, nb = load(sys.argv[2] + '/' + n)
    keys = [j for j in range(len(h)) if not (na[j] and nb[j]) or h[j] in ('year', 'cohort', 'issue_year', 'maturity')]
    vals = [j for j in range(len(h)) if j not in keys]
    def agg(body):
        d = collections.defaultdict(lambda: [0.] * len(vals)); c = collections.Counter()
        for r in body:
            k = tuple(r[j] for j in keys); c[k] += 1
            for i, j in enumerate(vals): d[k][i] += float(r[j] or 0)
        return d, c
    x, cx = agg(a); y, cy = agg(b)
    worst = (0., None)
    for k in set(x) | set(y):
        for i, (u, v) in enumerate(zip(x.get(k, [0.] * len(vals)), y.get(k, [0.] * len(vals)))):
            if abs(u - v) > worst[0]: worst = (abs(u - v), (k, h[vals[i]], u, v))
    odd = [(k, x.get(k), y.get(k)) for k in set(x) ^ set(y)]
    small = max((max(map(abs, v or [0])) for _, p, q in odd for v in (p, q) if v), default=0.)
    extra = [abs(x.get(k, y.get(k))[0]) for k in set(cx) | set(cy) if cx[k] != cy[k]]
    print(n, 'rows', len(a), len(b), 'keys', [h[j] for j in keys], 'max group diff %.3g' % worst[0], str(worst[1])[:200], '| keys only one side', len(odd), 'max amount there %.3g' % small)
