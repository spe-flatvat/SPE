"""OFF runs against the fixed M-25b control originals by git blob id (same local environment).
usage: identity.py REPO RUNS_DIR OUT_CSV"""
import csv
import subprocess
import sys
from pathlib import Path

repo, runs, out = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
COMMIT = '716a6dcbbe617fc0dfe81e613eddf44137faac5b'
RAW = 'handoff/claude-m25b-corporate-credit-20270101/raw'


def git(*a):
    return subprocess.run(['/usr/bin/git', *a], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


rows = []
for case in ['ZERO_SQ', 'ZERO_F', 'ZERO_N3', 'M05_SQ', 'M05_F', 'M05_N3']:
    for ref in ['CTRL_' + case, 'V0_' + case]:
        tree = git('ls-tree', '-r', COMMIT, f'{RAW}/{ref}')
        if tree:
            break
    base = {line.split('\t')[1].rsplit('/', 1)[1]: line.split()[2] for line in tree.split('\n') if line.endswith('.csv')}
    run = runs / ('X_OFF_' + case)
    have = [n for n in base if (run / n).exists()]
    diff = [n for n in have if git('hash-object', '--no-filters', str(run / n)) != base[n]]
    rows.append(dict(case=case, reference_commit=COMMIT, reference=f'{RAW}/{ref}', reference_files=len(base),
                     compared=len(have), different=len(diff), missing=len(base) - len(have),
                     produced=len(list(run.glob('*.csv')))))
with open(out, 'w', newline='') as h:
    w = csv.DictWriter(h, fieldnames=list(rows[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(r['case'], r['compared'], r['different'], r['missing'])
