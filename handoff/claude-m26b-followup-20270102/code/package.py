#!/usr/bin/env python3
"""package.py -- assemble handoff/claude-m26b-followup-20270102/ inside the sparse clone (no overwrite)."""
import csv
import hashlib
import shutil
import subprocess
from pathlib import Path

W = Path('/dev/shm/m26bf')
REPO = W / 'repo'
DST = REPO / 'handoff/claude-m26b-followup-20270102'
CODE, DELIVER, WORK = Path('/home/claude/m26bf/code'), Path('/home/claude/m26bf/deliver'), Path('/home/claude/m26bf/work')
PREV = 'handoff/claude-m26b-government-expenditure-20270102'
PREV_COMMIT = 'e5f5ed34a957ecdb80b8458a37c79540b4ee5826'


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
    base = list(csv.DictReader(open(REPO / PREV / 'results/Base_Reference.csv')))
    for r in base:
        if sha(W / 'fixed' / r['case'] / r['file']) != r['sha256']:
            raise SystemExit('control differs from reference: %s %s' % (r['case'], r['file']))
        known.setdefault(r['sha256'], ('', r['source_commit'], r['source_path']))
    copy(REPO / PREV / 'results/Base_Reference.csv', 'results/Base_Reference.csv')
    # raw files already fixed by M-26b: reference them instead of copying
    for r in csv.DictReader(open(REPO / PREV / 'Raw_Index.csv')):
        if not r['ref_commit']:
            known.setdefault(r['sha256'], ('', PREV_COMMIT, PREV + '/' + r['stored_path']))
    index = []
    reused = [W / 'm26b' / ('S1_DF_M05_' + p) for p in ('SQ', 'F', 'N3')]
    runs = [(d.name, d) for d in reused] + [(d.name[2:], d) for d in sorted((W / 'runs').glob('X_*'))]
    for name, run in runs:
        if name == 'S1_DF_M05_SQ' and run.parent.name == 'runs':
            name = 'RERUN_S1_DF_M05_SQ'
        for p in sorted(run.glob('*.csv')):
            digest = sha(p)
            if digest in known:
                stored, commit, ref = known[digest]
            else:
                stored, commit, ref = 'raw/%s/%s' % (name, p.name), '', ''
                copy(p, stored)
                known[digest] = (stored, '', '')
            index.append(dict(run=name, file=p.name, size=p.stat().st_size, sha256=digest,
                              stored_path=stored, ref_commit=commit, ref_path=ref))
    write_csv('Raw_Index.csv', index)
    for f in ('Report.md', 'Flow_Map.md', 'Comparison.md', 'Issue_Register.md', 'Reproduce.md'):
        copy(DELIVER / f, f)
    for f in ('M26BF.py', 'apply_netcur.py', 'jobs.py', 'batch.sh', 'unid_flows.py', 'classes.py', 'compare_f.py',
              'write_comparison_f.py', 'check_links_f.py', 'package.py', 'verify.py'):
        copy(CODE / f, 'code/' + f)
    copy(Path('/home/claude/m26b/code/M26B.py'), 'code/M26B.py')
    d = subprocess.run(['diff', '-ru', '-x', '__pycache__', 'stage', 'stage_net'], cwd=W, capture_output=True, text=True)
    (DST / 'code/Stage_Diff.patch').write_text(d.stdout)
    for f in ('jobs_check', 'jobs_saidx', 'jobs_net'):
        copy(WORK / (f + '.txt'), 'settings/' + f + '.txt')
        copy(WORK / (f + '.log'), 'results/logs/' + f + '.log')
    out = W / 'out'
    for src in ('UNID_Flows_Control.csv', 'UNID_Classes.csv', 'UNID_Balance.csv', 'Netting_Checks.csv', 'Neutrality.csv',
                'Link_Checks.csv', 'Checks_All_Runs.csv', 'Levels.csv', 'Variant_minus_Control.csv',
                'Policy_minus_SQ.csv', 'Annual.csv', 'Regression.txt'):
        copy(out / src, 'results/' + src)
    for src in ('Checks.csv', 'Summary.csv', 'Versus_SQ.csv'):
        copy(out / 'an' / src, 'results/Analyze_Candidate_' + src)
    manifest = [dict(path=str(p.relative_to(DST)), size=p.stat().st_size, sha256=sha(p))
                for p in sorted(DST.rglob('*')) if p.is_file()]
    write_csv('Manifest_SHA256.csv', manifest)
    size = sum(p.stat().st_size for p in DST.rglob('*') if p.is_file())
    stored = sum(1 for r in index if not r['ref_commit'] and r['stored_path'] == 'raw/%s/%s' % (r['run'], r['file']))
    print('files', len(manifest) + 1, 'bytes', size, 'index rows', len(index), 'stored', stored,
          'largest', max(r['size'] for r in manifest))


main()
