import csv, collections, sys, ast
from pathlib import Path
csv.field_size_limit(10**9)
old, new = Path('an_old/runs'), Path('an_new/runs')
print('run,files,identical_files,different_files,missing,extra,bracket_years,max_main_iterations,max_year,accepted_max_residual')
for d in sorted(new.glob('X_*')):
    o = old / d.name
    a = {p.name for p in o.glob('*.csv')}; b = {p.name for p in d.glob('*.csv')}
    same = sum((o / n).read_bytes() == (d / n).read_bytes() for n in a & b)
    rows = list(csv.DictReader(open(d / 'Iterations.csv')))
    br = collections.Counter(r['year'] for r in rows if r.get('m25f_div_bracket') in ('1', '1.0'))
    last = {}
    for r in rows: last[r['year']] = r
    it = max((int(r['iteration']), y) for y, r in last.items())
    mx = max(max(map(abs, ast.literal_eval(r['residual_vector']))) for r in last.values())
    print('%s,%d,%d,%d,%d,%d,%s,%d,%s,%.3g' % (d.name[2:], len(a), same, len(a & b) - same, len(a - b), len(b - a), ' '.join('%s:%d' % kv for kv in sorted(br.items())), it[0], it[1], mx))
