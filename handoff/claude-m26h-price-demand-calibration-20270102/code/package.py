#!/usr/bin/env python3
"""package.py -- assemble handoff/claude-m26h-price-demand-calibration-20270102/ in the sparse clone (no overwrite)."""
import csv
import hashlib
import shutil
import subprocess
from pathlib import Path

W = Path('/dev/shm/m26h')
REPO = W / 'repo'
DST = REPO / 'handoff/claude-m26h-price-demand-calibration-20270102'
CODE, DELIVER = Path('/home/claude/m26h/code'), Path('/home/claude/m26h/deliver')
G = 'handoff/claude-m26g-price-wage-demand-20270102'
G_COMMIT = '7041c4a951338988ab486b35248e0a230b3db8f1'
csv.field_size_limit(10**9)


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
    old, known = {}, {}
    for r in csv.DictReader(open(REPO / G / 'Raw_Index.csv')):
        commit, path = (r['ref_commit'], r['ref_path']) if r['ref_commit'] else (G_COMMIT, G + '/' + r['stored_path'])
        old[r['run'], r['file']] = (r['sha256'], r['size'], commit, path)
        known.setdefault(r['sha256'], (commit, path))
    reused, index, stored_here = [], [], {}
    wanted = {d.name[2:] for d in (W / 'prior').glob('X_*')} - {'R_DF_M05_SQ'}
    found = set()
    for (run, file), (digest, size, commit, path) in sorted(old.items()):
        if run in wanted:
            if sha(W / 'prior' / ('X_' + run) / file) != digest:
                raise SystemExit('reused original differs: %s %s' % (run, file))
            found.add(run)
            reused.append(dict(run=run, file=file, size=size, sha256=digest, source_commit=commit, source_path=path))
            index.append(dict(run=run, file=file, size=size, sha256=digest, stored_path='', ref_commit=commit,
                              ref_path=path))
    if found != wanted:
        raise SystemExit('unindexed reused runs: %s' % sorted(wanted - found))
    write_csv('results/Reused_Reference.csv', reused)
    for run in sorted((W / 'runs').glob('X_*')):
        name = run.name[2:]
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
    for f in ('M26H.py', 'apply_m26h.py', 'jobs.py', 'compare_m26h.py', 'm26g_compare.py', 'price_identity.py',
              'tables_m26h.py', 'package.py', 'verify.py'):
        copy(CODE / f, 'code/' + f)
    for f in ('materialize.py', 'sha_compare.py'):
        copy('/home/claude/m26f/code/' + f, 'code/' + f)
    copy('/home/claude/m26e/code/checks_m26e.py', 'code/checks_m26e.py')
    copy('/home/claude/m26d/code/batch.sh', 'code/batch.sh')
    d = subprocess.run(['diff', '-ruN', '-x', '__pycache__', 'stage_g', 'stage_h'], cwd=W, capture_output=True, text=True)
    (DST / 'code/Stage_Diff.patch').write_text(d.stdout)
    for f in ('jobs_smoke', 'jobs_rep', 'jobs_main', 'jobs_shock', 'jobs_extra', 'jobs_extra_rejected', 'jobs_diag'):
        copy(W / 'work' / (f + '.txt'), 'settings/' + f + '.txt')
    for f in sorted((W / 'work').glob('*.log')):
        copy(f, 'results/logs/' + f.name)
    for root, label in (('runs_failed', 'failed'), ('runs_diag', 'diagnostic'), ('runs_rejected', 'rejected_rerun')):
        for log in sorted((W / root).glob('X_*/job/staged/*/Execution.log')):
            copy(log, 'results/logs/%s/%s_Execution.log' % (label, log.relative_to(W / root).parts[0][2:]))
    for f in ('Annual', 'Levels', 'Candidate_minus_Base', 'Policy_minus_SQ', 'Variant_minus_Reference', 'Interaction',
              'Shock_Deviation_Annual', 'Shock_Reached', 'Checks_All_Runs', 'Funding_Checks', 'Price_Identity',
              'OFF_Regression', 'Failures'):
        copy(W / 'results' / (f + '.csv'), 'results/%s.csv' % f)
    for g in ('CK', 'K', 'CKSL'):
        for src in ('Checks.csv', 'Summary.csv', 'Versus_SQ.csv'):
            copy(W / 'results' / ('accounting_' + g) / src, 'results/Analyze_%s_%s' % (g, src))
    manifest = [dict(path=str(p.relative_to(DST)), size=p.stat().st_size, sha256=sha(p))
                for p in sorted(DST.rglob('*')) if p.is_file()]
    write_csv('Manifest_SHA256.csv', manifest)
    size = sum(p.stat().st_size for p in DST.rglob('*') if p.is_file())
    print('files', len(manifest) + 1, 'bytes', size, 'index rows', len(index), 'stored raw', len(stored_here),
          'largest', max(r['size'] for r in manifest), 'runs', len({r['run'] for r in index}), 'reused', len(wanted),
          'reused files', len(reused))


main()
