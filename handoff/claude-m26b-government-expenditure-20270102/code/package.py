#!/usr/bin/env python3
"""package.py -- assemble handoff/claude-m26b-government-expenditure-20270102/ inside the sparse clone (no overwrite)."""
import csv
import hashlib
import shutil
import subprocess
from pathlib import Path

W = Path('/dev/shm/m26b')
REPO = W / 'repo'
NAME = 'handoff/claude-m26b-government-expenditure-20270102'
DST = REPO / NAME
CODE, DELIVER, WORK = Path('/home/claude/m26b/code'), Path('/home/claude/m26b/deliver'), Path('/home/claude/m26b/work')
BASE_REF = REPO / 'handoff/claude-m26a-growth-linkage-20270102/results/Base_Reference.csv'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def copy(src, rel):
    t = DST / rel
    t.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, t)


def write_csv(rel, rows):
    t = DST / rel
    t.parent.mkdir(parents=True, exist_ok=True)
    with open(t, 'w', newline='') as h:
        w = csv.DictWriter(h, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def main():
    if DST.exists():
        raise SystemExit('destination exists: refuse to overwrite')
    known = {}
    base = list(csv.DictReader(open(BASE_REF)))
    for r in base:
        fixed = W / 'fixed' / ('X_' + r['case']) / r['file']
        if sha(fixed) != r['sha256']:
            raise SystemExit('control differs from reference: %s %s' % (r['case'], r['file']))
        known.setdefault(r['sha256'], ('', r['source_commit'], r['source_path']))
    copy(BASE_REF, 'results/Base_Reference.csv')
    index = []
    runs = sorted((W / 'runs').glob('X_*'), key=lambda r: (not r.name.startswith('X_OB'), r.name))
    for run in runs:
        for p in sorted(run.glob('*.csv')):
            name, digest = run.name[2:], sha(p)
            if digest in known:
                stored, commit, ref = known[digest]
            else:
                stored, commit, ref = 'raw/%s/%s' % (name, p.name), '', ''
                copy(p, stored)
                known[digest] = (stored, '', '')
            index.append(dict(run=name, file=p.name, size=p.stat().st_size, sha256=digest,
                              stored_path=stored, ref_commit=commit, ref_path=ref))
    write_csv('Raw_Index.csv', index)
    for f in ('Report.md', 'Expenditure_Map.md', 'Comparison.md', 'Issue_Register.md', 'Reproduce.md'):
        copy(DELIVER / f, f)
    for f in ('M26B.py', 'apply_m26b.py', 'decompose_unid.py', 'unid_balance.py', 'shares.py', 'gfs.py', 'compare.py',
              'check_links.py', 'write_comparison.py', 'jobs.py', 'batch26b.sh', 'package.py', 'verify.py'):
        copy(CODE / f, 'code/' + f)
    for f in ('checks_all.py', 'offcmp.py'):
        copy(Path('/home/claude/m26/code') / f, 'code/' + f)
    d = subprocess.run(['diff', '-ru', '-x', '__pycache__', 'stage', 'stage_m26b'], cwd=W, capture_output=True, text=True)
    (DST / 'code/Stage_Diff.patch').write_text(d.stdout)
    for f in ('jobs_smoke', 'jobs_main', 'jobs_single'):
        copy(WORK / (f + '.txt'), 'settings/' + f + '.txt')
    for f in ('batch_main.log', 'batch_single.log', 'jobs_smoke.log'):
        copy(WORK / f, 'results/logs/' + f)
    out = W / 'out'
    for src, rel in (('unid_decomposition_base.csv', 'unid_decomposition.csv'),
                     ('unid_balance_base.csv', 'unid_balance.csv'),
                     ('unid_balance_linked.csv', 'unid_balance_linked.csv'),
                     ('Link_Checks.csv', 'Link_Checks.csv'), ('Checks.csv', 'Checks_All_Runs.csv'),
                     ('analyze_lk/Checks.csv', 'Checks_Analyze_Linked.csv'),
                     ('analyze_lk/Summary.csv', 'Analyze_Summary_Linked.csv'),
                     ('analyze_lk/Versus_SQ.csv', 'Analyze_Versus_SQ_Linked.csv'),
                     ('cmp/Levels.csv', 'Levels.csv'), ('cmp/Link_minus_Control.csv', 'Link_minus_Control.csv'),
                     ('cmp/Policy_minus_SQ.csv', 'Policy_minus_SQ.csv'), ('cmp/Annual.csv', 'Annual.csv'),
                     ('Shares.txt', 'Shares.txt'), ('Regression.txt', 'Regression.txt')):
        copy(out / src, 'results/' + rel)
    manifest = [dict(path=str(p.relative_to(DST)), size=p.stat().st_size, sha256=sha(p))
                for p in sorted(DST.rglob('*')) if p.is_file()]
    write_csv('Manifest_SHA256.csv', manifest)
    size = sum(p.stat().st_size for p in DST.rglob('*') if p.is_file())
    stored = sum(1 for r in index if not r['ref_commit'] and r['stored_path'] == 'raw/%s/%s' % (r['run'], r['file']))
    print('files', len(manifest) + 1, 'bytes', size, 'index rows', len(index), 'stored', stored,
          'largest', max(r['size'] for r in manifest))


main()
