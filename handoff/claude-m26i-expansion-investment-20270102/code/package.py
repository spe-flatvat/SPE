#!/usr/bin/env python3
"""package.py -- assemble handoff/claude-m26i-expansion-investment-20270102/ in the sparse clone (no overwrite)."""
import csv
import hashlib
import shutil
import subprocess
from pathlib import Path

W = Path('/dev/shm/m26i')
REPO = W / 'repo'
DST = REPO / 'handoff/claude-m26i-expansion-investment-20270102'
CODE, DELIVER = Path('/home/claude/m26i/code'), Path('/home/claude/m26i/deliver')
H = 'handoff/claude-m26h-price-demand-calibration-20270102'
H_COMMIT = '2b9646e3802bc218656d787e7549b1f4afa026b9'
csv.field_size_limit(10**9)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def copy(src, rel):
    t = DST / rel
    t.parent.mkdir(parents=True, exist_ok=True)
    if t.exists():
        raise SystemExit('refuse to overwrite %s' % rel)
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
    fixed, known = {}, {}
    for r in csv.DictReader(open(REPO / H / 'Raw_Index.csv')):
        commit, path = (r['ref_commit'], r['ref_path']) if r['ref_commit'] else (H_COMMIT, H + '/' + r['stored_path'])
        fixed.setdefault((r['file'], r['sha256']), (commit, path))
        known.setdefault(r['sha256'], (commit, path))
    used = [r['run'] for r in csv.DictReader(open(W / 'work/results/Levels.csv'))]
    new = {d.name[2:]: d for root in ('runs', 'runs_diag', 'runs_failed_af1') for d in sorted((W / root).glob('X_*'))
           if root != 'runs_failed_af1'}
    reused_names = sorted(set(used) - set(new))
    reused, index, stored_here = [], [], {}
    for run in reused_names:
        files = sorted((W / 'prior' / ('X_' + run)).glob('*.csv'))
        if not files:
            raise SystemExit('no files for reused run %s' % run)
        for p in files:
            digest = sha(p)
            if (p.name, digest) not in fixed:
                raise SystemExit('reused original not in the M-26h index: %s %s' % (run, p.name))
            commit, path = fixed[p.name, digest]
            size = p.stat().st_size
            reused.append(dict(run=run, file=p.name, size=size, sha256=digest, source_commit=commit, source_path=path))
            index.append(dict(run=run, file=p.name, size=size, sha256=digest, stored_path='', ref_commit=commit,
                              ref_path=path))
    write_csv('results/Reused_Reference.csv', reused)
    for name, run in sorted(new.items()):
        for p in sorted(run.glob('*.csv')):
            digest = sha(p)
            commit = ref = stored = ''
            if digest in known:
                commit, ref = known[digest]
            elif digest in stored_here:
                stored = stored_here[digest]
            else:
                stored = 'raw/%s/%s' % (name, p.name)
                copy(p, stored)
                stored_here[digest] = stored
            index.append(dict(run=name, file=p.name, size=p.stat().st_size, sha256=digest,
                              stored_path=stored, ref_commit=commit, ref_path=ref))
    write_csv('Raw_Index.csv', index)
    for f in ('Report.md', 'Mechanism.md', 'Calibration.md', 'Comparison.md', 'Issue_Register.md', 'Reproduce.md'):
        copy(DELIVER / f, f)
    for f in ('M26I.py', 'apply_m26i.py', 'jobs.py', 'compare_m26i.py', 'm26g_compare.py', 'price_identity.py',
              'decomp.py', 'tables_m26i.py', 'regress.py', 'restore.py', 'diag_patch.py', 'checks_m26e.py', 'batch.sh',
              'package.py', 'verify.py'):
        copy(CODE / f, 'code/' + f)
    d = subprocess.run(['diff', '-ruN', '-x', '__pycache__', 'stage_h', 'stage_i'], cwd=W, capture_output=True, text=True)
    (DST / 'code/Stage_Diff.patch').write_text(d.stdout)
    for f in ('jobs_smoke.txt', 'jobs_main.txt', 'jobs_sens.txt', 'jobs_shock.txt'):
        copy(W / 'work/settings' / f, 'settings/' + f)
    for f in ('jobs_af.txt', 'jobs_diag.txt'):
        copy(W / 'work' / f, 'settings/' + f)
    for f in sorted((W / 'work').glob('*.log')):
        copy(f, 'results/logs/' + f.name)
    for root, label in (('runs_failed_af1', 'failed_invest_first'), ('runs_diag', 'diagnostic')):
        for log in sorted((W / root).glob('X_*/job/staged/*/Execution.log')):
            copy(log, 'results/logs/%s/%s_Execution.log' % (label, log.relative_to(W / root).parts[0][2:]))
    for f in ('Annual', 'Levels', 'Candidate_minus_Base', 'Policy_minus_SQ', 'Variant_minus_Reference', 'Interaction',
              'Checks_All_Runs', 'Funding_Checks', 'Price_Identity', 'OFF_Regression', 'Failures', 'Decomposition'):
        copy(W / 'work/results' / (f + '.csv'), 'results/%s.csv' % f)
    for f in ('Checks.csv', 'Summary.csv', 'Versus_SQ.csv'):
        copy(W / 'work/an' / f, 'results/Analyze_M_' + f)
    manifest = [dict(path=str(p.relative_to(DST)), size=p.stat().st_size, sha256=sha(p))
                for p in sorted(DST.rglob('*')) if p.is_file()]
    write_csv('Manifest_SHA256.csv', manifest)
    size = sum(p.stat().st_size for p in DST.rglob('*') if p.is_file())
    print('files', len(manifest) + 1, 'bytes', size, 'index rows', len(index), 'stored raw', len(stored_here),
          'largest', max(r['size'] for r in manifest), 'new runs', len(new), 'reused', len(reused_names),
          'reused files', len(reused))


main()
