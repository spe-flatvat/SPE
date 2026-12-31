"""Where does each run first take a different number of solver iterations from the formal original?"""
import csv, io, json, subprocess, collections
from pathlib import Path
index = list(csv.DictReader(open('inputs/Raw_Index.csv', encoding='utf-8-sig')))
def formal(case, name):
    [r] = [r for r in index if r['case'] == case and r['path'].split('/', 2)[2] == name]
    return subprocess.run(['/usr/bin/git', 'cat-file', 'blob', r['source_commit'] + ':' + r['source_path']], cwd='spe', capture_output=True, check=True).stdout.decode('utf-8-sig')
def table(text):
    by = collections.defaultdict(list)
    for r in csv.DictReader(io.StringIO(text)): by[r['year']].append(r)
    return by
result = {}
for case in ('ZERO_N3', 'M05_SQ', 'M05_F', 'M05_N3'):
    ref = table(formal(case, 'Iterations.csv'))
    for label, path in [('native', Path('work/nat_' + case) / 'runs' / ('X_' + case) / 'Iterations.csv'),
                        ('browser', Path('browser') / case / 'files' / 'runs' / ('X_' + case) / 'Iterations.csv')]:
        got = table(path.read_text(encoding='utf-8-sig'))
        diff = [y for y in sorted(ref) if len(got.get(y, [])) != len(ref[y])]
        entry = dict(years_with_different_iteration_count=len(diff), first_year=diff[0] if diff else None)
        if diff:
            y = diff[0]; a, b = got[y], ref[y]; k = min(len(a), len(b)) - 1
            entry.update(iterations_run=len(a), iterations_formal=len(b),
                         at_iteration=k + 1, row_run={c: v for c, v in a[k].items()}, row_formal={c: v for c, v in b[k].items()})
        result.setdefault(case, {})[label] = entry
        print(case, label, {k: v for k, v in entry.items() if not k.startswith('row_')})
        if diff:
            for c in entry['row_run']:
                if entry['row_run'][c] != entry['row_formal'][c]: print('     ', c, entry['row_run'][c][:40], '| formal', entry['row_formal'][c][:40])
Path('work/iterations.json').write_text(json.dumps(result, indent=1) + '\n')
