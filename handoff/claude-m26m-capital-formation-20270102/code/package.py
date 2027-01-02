#!/usr/bin/env python3
"""package.py <work dir> <repo worktree>: copy the M-26m delivery, index every run output and write the manifest.
Run outputs identical to a fixed original are referenced, not copied.  Refuses to overwrite an existing delivery."""
import csv
import hashlib
import io
import shutil
import subprocess
import sys
from pathlib import Path

csv.field_size_limit(10**9)
W, REPO = Path(sys.argv[1]), Path(sys.argv[2])
NAME = 'handoff/claude-m26m-capital-formation-20270102'
DST = REPO / NAME
if DST.exists():
    raise SystemExit('destination exists: refuse to overwrite')


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def copy(src, rel):
    t = DST / rel
    t.parent.mkdir(parents=True, exist_ok=True)
    assert not t.exists(), rel
    shutil.copyfile(src, t)


def write_csv(rel, rows):
    t = DST / rel
    t.parent.mkdir(parents=True, exist_ok=True)
    with open(t, 'w', newline='', encoding='utf-8') as h:
        w = csv.DictWriter(h, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def table(commit, path):
    raw = subprocess.run(['git', '-C', str(REPO), 'show', '%s:%s' % (commit, path)], check=True, capture_output=True).stdout
    return list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))


# fixed originals already in the repository, by content
known = {}
for r in csv.DictReader(open(W / 'prior/Sources.csv')):
    known.setdefault(r['sha256'], (r['ref_commit'], r['ref_path']))
for commit, base in (('90d3113e34aad1319392476b43067e811aa38ced', 'handoff/claude-m26l-growth-decomposition-20270102'),
                     ('03676af84e4b32db6c8a8a6bf8e6975c22c45d69', 'handoff/claude-m26j-provisional-integration-20270102'),
                     ('3469a97acf583c2ba9d966d6523f0da6bd3db4f6', 'handoff/claude-m26i-expansion-investment-20270102'),
                     ('2b9646e3802bc218656d787e7549b1f4afa026b9', 'handoff/claude-m26h-price-demand-calibration-20270102')):
    for r in table(commit, base + '/Raw_Index.csv'):
        if r['ref_commit']:
            ref = (r['ref_commit'], r['ref_path'])
        else:
            p = r['stored_path'] if r['stored_path'].startswith('handoff/') else base + '/' + r['stored_path']
            ref = (commit, p)
        known.setdefault(r['sha256'], ref)
for r in table('d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74', 'engine/m24_v7_candidate/data/Raw_Index.csv'):
    known.setdefault(r['sha256'], (r['source_commit'], r['source_path']))

for rel in ('Report.md', 'Capital_Connection_Audit.md', 'Calibration_Basis.md', 'Issue_Register.md', 'Reproduce.md'):
    copy(W / 'deliver' / rel, rel)
for p in sorted((W / 'out').glob('*.csv')) + [W / 'out/Regression_OFF.txt']:
    copy(p, 'results/' + p.name)
for p in sorted((W / 'code').glob('*')):
    if p.is_file() and p.name != 'peek.py':
        copy(p, 'code/' + p.name)
for p in sorted((W / 'settings').glob('*.txt')):
    copy(p, 'settings/' + p.name)
for p in sorted((W / 'settings').glob('*.log')):
    copy(p, 'results/logs/' + p.name)
copy(W / 'work/jobs_p_m26j.txt', 'settings/jobs_p_from_m26j.txt')
copy(W / 'prior/Sources.csv', 'data/Sources_Originals.csv')

index, stored = [], {}
runs = sorted((W / 'runs').glob('X_*'))
for run in runs:
    label = run.name[2:]
    for log in sorted(run.glob('job/staged/*/Execution.log')):
        copy(log, 'results/logs/execution/%s_Execution.log' % label)
    for p in sorted(run.glob('*.csv')):
        digest = sha(p)
        commit = ref = path = ''
        if digest in known:
            commit, ref = known[digest]
        elif digest in stored:
            path = stored[digest]
        else:
            path = 'raw/%s/%s' % (label, p.name)
            copy(p, path)
            stored[digest] = path
        index.append(dict(run=label, file=p.name, size=p.stat().st_size, sha256=digest, stored_path=path,
                          ref_commit=commit, ref_path=ref))
write_csv('Raw_Index.csv', index)
manifest = [dict(path=str(p.relative_to(DST)), size=p.stat().st_size, sha256=sha(p))
            for p in sorted(DST.rglob('*')) if p.is_file()]
write_csv('Manifest_SHA256.csv', manifest)
size = sum(p.stat().st_size for p in DST.rglob('*') if p.is_file())
print('files', len(manifest) + 1, 'bytes', size, 'index rows', len(index), 'stored raw', len(stored),
      'largest', max(r['size'] for r in manifest), 'runs', len(runs), 'runs with csv', len({r['run'] for r in index}))
