#!/usr/bin/env python3
"""package.py <work dir> <repo worktree>: copy the delivery, index every run output and write the manifest.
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
NAME = 'handoff/claude-m26j-provisional-integration-20270102'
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
for commit, base in (('3469a97acf583c2ba9d966d6523f0da6bd3db4f6', 'handoff/claude-m26i-expansion-investment-20270102'),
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
for name in ('prior', 'prior2', 'prior_diag'):
    for r in csv.DictReader(open(W / name / 'Sources.csv')):
        known.setdefault(r['sha256'], (r['ref_commit'], r['ref_path']))

for rel in ('Report.md', 'Issue_Register.md', 'UI_Handoff.md', 'Reproduce.md'):
    copy(W / 'deliver' / rel, rel)
for sub in ('data', 'settings', 'results', 'code'):
    for p in sorted((W / 'deliver' / sub).rglob('*')):
        if p.is_file():
            copy(p, '%s/%s' % (sub, p.relative_to(W / 'deliver' / sub)))
for f in ('restore_generations.py', 'build_data.py', 'control_references.py', 'settings_table.py', 'report_tables.py',
          'checks_strict.py', 'env_difference.py', 'package.py', 'verify.py'):
    copy(W / 'code' / f, 'code/' + f)
for src, f in (('/home/claude/m26d/code/batch.sh', 'batch.sh'), ('/home/claude/m26i/code/regress.py', 'regress.py'),
               ('/home/claude/m26i/code/price_identity.py', 'price_identity.py'),
               ('/home/claude/m26i/code/checks_m26e.py', 'checks_m26e.py'),
               ('/home/claude/m26g/code/compare_m26g.py', 'm26g_compare.py'), ('/home/claude/h37/code/analyze.py', 'analyze.py')):
    copy(Path(src), 'code/' + f)
for name, f in (('Sources_Comparison.csv', W / 'prior/Sources.csv'), ('Sources_Diagnostic.csv', W / 'prior_diag/Sources.csv')):
    copy(f, 'data/' + name)
for f in ('batch_int.log', 'batch_fix.log', 'batch_formal.log'):
    copy(W / 'work' / f, 'results/logs/' + f)

index, stored = [], {}
runs = sorted((W / 'runs').glob('X_*')) + sorted((W / 'runs_formal').glob('X_*'))
for run in runs:
    label = run.name[2:]
    logs = sorted(run.glob('job/staged/*/Execution.log'))
    failed = label.startswith('OFFV_')
    for log in logs:
        copy(log, 'results/logs/%s/%s_Execution.log' % ('failed_off_guard' if failed else 'execution', label))
    for p in sorted(run.glob('*.csv')):
        digest = sha(p)
        commit = ref = path = ''
        if label.startswith('P_') and W.joinpath('runs', 'X_' + label) == run and digest not in known and digest not in stored:
            path = 'raw/%s/%s' % (label, p.name)
        elif digest in known:
            commit, ref = known[digest]
        elif digest in stored:
            path = stored[digest]
        else:
            path = 'raw/%s/%s' % (label, p.name)
        if path and digest not in stored:
            copy(p, path)
            stored[digest] = path
        index.append(dict(run=label, file=p.name, size=p.stat().st_size, sha256=digest, stored_path=path,
                          ref_commit=commit, ref_path=ref))
write_csv('Raw_Index.csv', index)
# the comparison data must have been built from exactly these P outputs
manifest = [dict(path=str(p.relative_to(DST)), size=p.stat().st_size, sha256=sha(p))
            for p in sorted(DST.rglob('*')) if p.is_file()]
write_csv('Manifest_SHA256.csv', manifest)
size = sum(p.stat().st_size for p in DST.rglob('*') if p.is_file())
print('files', len(manifest) + 1, 'bytes', size, 'index rows', len(index), 'stored raw', len(stored),
      'largest', max(r['size'] for r in manifest), 'runs', len(runs), 'runs with csv', len({r['run'] for r in index}))
