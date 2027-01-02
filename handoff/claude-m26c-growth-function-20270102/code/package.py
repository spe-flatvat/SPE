#!/usr/bin/env python3
"""package.py -- assemble handoff/claude-m26c-growth-function-20270102/ inside the sparse clone (no overwrite)."""
import csv
import hashlib
import shutil
import subprocess
from pathlib import Path

W = Path('/dev/shm/m26c')
REPO = W / 'repo'
DST = REPO / 'handoff/claude-m26c-growth-function-20270102'
CODE, DELIVER, WORK = Path('/home/claude/m26c/code'), Path('/home/claude/m26c/deliver'), Path('/home/claude/m26c/work')
A = 'handoff/claude-m26b-government-expenditure-20270102'
A_COMMIT = 'e5f5ed34a957ecdb80b8458a37c79540b4ee5826'
B = 'handoff/claude-m26b-followup-20270102'
B_COMMIT = '465fbd517bff2fd16551eb8dbf2d7b14c3ed68f2'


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
    base = list(csv.DictReader(open(REPO / A / 'results/Base_Reference.csv')))
    for r in base:
        if sha(W / 'fixed' / r['case'] / r['file']) != r['sha256']:
            raise SystemExit('control differs from reference: %s %s' % (r['case'], r['file']))
        known.setdefault(r['sha256'], (r['source_commit'], r['source_path']))
    copy(REPO / A / 'results/Base_Reference.csv', 'results/Base_Reference.csv')
    # SAIDX controls: fixed by M-26b (DF_M05) and its follow-up
    saidx = []
    for folder, commit, prefix in ((A, A_COMMIT, 'S1_DF_M05_'), (B, B_COMMIT, 'S1_')):
        for r in csv.DictReader(open(REPO / folder / 'Raw_Index.csv')):
            if not r['run'].startswith(prefix):
                continue
            c, p = (r['ref_commit'], r['ref_path']) if r['ref_commit'] else (commit, folder + '/' + r['stored_path'])
            case = r['run'][3:]
            if sha(W / 'saidx' / case / r['file']) != r['sha256']:
                raise SystemExit('SAIDX control differs: %s %s' % (case, r['file']))
            saidx.append(dict(case=case, file=r['file'], size=r['size'], sha256=r['sha256'], source_commit=c, source_path=p))
            known.setdefault(r['sha256'], (c, p))
    if len({x['case'] for x in saidx}) != 12:
        raise SystemExit('SAIDX controls incomplete')
    write_csv('results/SAIDX_Reference.csv', saidx)
    index, stored_here = [], {}
    for run in sorted((W / 'runs').glob('X_*')):
        for p in sorted(run.glob('*.csv')):
            digest = sha(p)
            commit = ref = ''
            if digest in known:
                commit, ref = known[digest]
                stored = ''
            elif digest in stored_here:
                stored = stored_here[digest]
            else:
                stored = 'raw/%s/%s' % (run.name[2:], p.name)
                copy(p, stored)
                stored_here[digest] = stored
            index.append(dict(run=run.name[2:], file=p.name, size=p.stat().st_size, sha256=digest,
                              stored_path=stored, ref_commit=commit, ref_path=ref))
    write_csv('Raw_Index.csv', index)
    for f in ('Report.md', 'Function_Map.md', 'Comparison.md', 'Interaction_Sensitivity.md', 'Issue_Register.md',
              'Reproduce.md'):
        copy(DELIVER / f, f)
    for f in ('M26C.py', 'apply_m26c.py', 'jobs.py', 'batch.sh', 'materialize.py', 'compare.py', 'interaction.py',
              'write_tables.py', 'check_equations.py', 'cmp.py', 'package.py', 'verify.py'):
        copy(CODE / f, 'code/' + f)
    d = subprocess.run(['diff', '-ruN', '-x', '__pycache__', 'stage_base', 'stage_c'], cwd=W, capture_output=True, text=True)
    (DST / 'code/Stage_Diff.patch').write_text(d.stdout)
    for f in ('jobs_smoke', 'jobs_main', 'jobs_single', 'jobs_shock'):
        copy(WORK / (f + '.txt'), 'settings/' + f + '.txt')
        copy(WORK / (f + '.log'), 'results/logs/' + f + '.log')
    out = W / 'out'
    for src in ('Levels.csv', 'Variant_minus_Control.csv', 'Policy_minus_SQ.csv', 'Annual.csv', 'Shock_Effects_Annual.csv',
                'Shock_Effects_Summary.csv', 'Interaction_Annual.csv', 'Interaction_Summary.csv', 'Equation_Checks.csv',
                'Checks_All_Runs.csv', 'Regression.txt'):
        copy(out / src, 'results/' + src)
    for src in ('Checks.csv', 'Summary.csv', 'Versus_SQ.csv'):
        copy(out / 'an' / src, 'results/Analyze_Candidate_' + src)
    manifest = [dict(path=str(p.relative_to(DST)), size=p.stat().st_size, sha256=sha(p))
                for p in sorted(DST.rglob('*')) if p.is_file()]
    write_csv('Manifest_SHA256.csv', manifest)
    size = sum(p.stat().st_size for p in DST.rglob('*') if p.is_file())
    print('files', len(manifest) + 1, 'bytes', size, 'index rows', len(index), 'stored raw', len(stored_here),
          'largest', max(r['size'] for r in manifest), 'runs', len({r['run'] for r in index}))


main()
