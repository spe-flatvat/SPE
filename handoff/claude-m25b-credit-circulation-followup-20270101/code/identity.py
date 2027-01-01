"""Byte identity of re-run controls against the fixed M-25b originals by git blob id (no download).
usage: identity.py RUNS_DIR OUT_CSV"""
import csv, subprocess, sys
from pathlib import Path

runs, out = Path(sys.argv[1]), sys.argv[2]
REPO, COMMIT = '/home/claude/h4/n', '716a6dcbbe617fc0dfe81e613eddf44137faac5b'
RAW = 'handoff/claude-m25b-corporate-credit-20270101/raw'


def tree(path):
    t = subprocess.run(['/usr/bin/git', 'ls-tree', '-r', COMMIT, path], cwd=REPO, check=True, capture_output=True,
                       text=True).stdout.split('\n')
    return {line.split('\t')[1].rsplit('/', 1)[1]: line.split()[2] for line in t if line}


rows = []
for case in ['ZERO_SQ', 'ZERO_F', 'ZERO_N3', 'M05_SQ', 'M05_F', 'M05_N3']:
    for v in ['V0', 'FULL']:
        run = runs / f'X_{v}_{case}'
        if not run.is_dir():
            continue
        refs = ['V0_' + case, 'CTRL_' + case] if v == 'V0' else ['FULL_' + case]
        base = {}
        for ref in refs:
            base = tree(f'{RAW}/{ref}')
            if base:
                break
        if not base:   # official base raw files on local disk
            source = Path('/home/claude/h27/work/base') / case
            base = {p.name: subprocess.run(['/usr/bin/git', 'hash-object', str(p)], cwd=REPO, check=True,
                                           capture_output=True, text=True).stdout.strip() for p in source.glob('*.csv')}
            ref = 'OFFICIAL_BASE_' + case
        names = sorted(n for n in base if n.endswith('.csv') and (run / n).exists())
        diff = []
        for n in names:
            h = subprocess.run(['/usr/bin/git', 'hash-object', '--no-filters', str(run / n)], cwd=REPO, check=True,
                               capture_output=True, text=True).stdout.strip()
            if h != base[n]:
                diff.append(n)
        missing = sorted(n for n in base if n.endswith('.csv') and not (run / n).exists())
        rows.append(dict(variant=v, case=case, reference=ref, files_compared=len(names), files_different=len(diff),
                         files_missing=len(missing), different=' '.join(diff[:8])))
with open(out, 'w', newline='') as h:
    w = csv.DictWriter(h, fieldnames=list(rows[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(r)
