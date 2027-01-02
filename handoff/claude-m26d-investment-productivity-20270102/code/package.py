#!/usr/bin/env python3
"""package.py -- assemble handoff/claude-m26d-investment-productivity-20270102/ in the sparse clone (no overwrite)."""
import csv
import hashlib
import shutil
import subprocess
from pathlib import Path

W = Path('/dev/shm/m26d')
REPO = W / 'repo'
DST = REPO / 'handoff/claude-m26d-investment-productivity-20270102'
CODE, DELIVER, WORK = [Path('/home/claude/m26d') / x for x in ('code', 'deliver', 'work')]
C = 'handoff/claude-m26c-growth-function-20270102'
C_COMMIT = '51859ed82d149b2d304afa56d25ed4a4170c8a33'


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
    known, refs = {}, []

    def reference(group, case, file, size, digest, commit, path):
        refs.append(dict(group=group, case=case, file=file, size=size, sha256=digest, source_commit=commit,
                         source_path=path))
        known.setdefault(digest, (commit, path))

    # fixed originals reused without rerunning: OFF and SAIDX (indexed by M-26c), M-26c integrated candidate
    for name, group in (('Base_Reference', 'OFF'), ('SAIDX_Reference', 'SAIDX')):
        for r in csv.DictReader(open(REPO / C / ('results/%s.csv' % name))):
            p = W / ('fixed' if group == 'OFF' else 'saidx') / r['case'] / r['file']
            if sha(p) != r['sha256']:
                raise SystemExit('control differs: %s %s %s' % (group, r['case'], r['file']))
            reference(group, r['case'], r['file'], r['size'], r['sha256'], r['source_commit'], r['source_path'])
    for r in csv.DictReader(open(REPO / C / 'Raw_Index.csv')):
        if r['run'].startswith('C_'):
            commit, path = (r['ref_commit'], r['ref_path']) if r['ref_commit'] else (C_COMMIT, C + '/' + r['stored_path'])
            case = r['run'][2:]
            if sha(W / 'm26ccand' / case / r['file']) != r['sha256']:
                raise SystemExit('M26C reference differs: %s %s' % (case, r['file']))
            reference('M26C', case, r['file'], r['size'], r['sha256'], commit, path)
    write_csv('results/Reused_Reference.csv', refs)
    index, stored_here = [], {}
    runs = sorted((W / 'runs').glob('X_*')) + sorted((W / 'runs_recheck').glob('X_*'))
    for run in runs:
        name = run.name[2:] if run.parent.name == 'runs' else 'recheck_' + run.name[2:]
        for p in sorted(run.glob('*.csv')):
            digest = sha(p)
            commit = ref = ''
            if digest in known:
                commit, ref = known[digest]
                stored = ''
            elif digest in stored_here:
                stored = stored_here[digest]
            else:
                stored = 'raw/%s/%s' % (name, p.name)
                copy(p, stored)
                stored_here[digest] = stored
            index.append(dict(run=name, file=p.name, size=p.stat().st_size, sha256=digest,
                              stored_path=stored, ref_commit=commit, ref_path=ref))
    write_csv('Raw_Index.csv', index)
    for f in ('Report.md', 'Function_Map.md', 'Comparison.md', 'Interaction_Sensitivity.md', 'Issue_Register.md',
              'Reproduce.md'):
        copy(DELIVER / f, f)
    copy(DELIVER / 'price_coef_check.out', 'results/price_coef_check.out')
    for f in ('M26D.py', 'apply_m26d.py', 'jobs.py', 'jobs_pairs.py', 'batch.sh', 'compare.py', 'shocks.py',
              'write_tables.py', 'check_equations.py', 'price_coef_check.py', 'package.py', 'verify.py'):
        copy(CODE / f, 'code/' + f)
    d = subprocess.run(['diff', '-ruN', '-x', '__pycache__', 'stage_c', 'stage_d'], cwd=W, capture_output=True, text=True)
    (DST / 'code/Stage_Diff.patch').write_text(d.stdout)
    for f in ('jobs_smoke', 'jobs_smoke2', 'jobs_main', 'jobs_single', 'jobs_sens', 'jobs_shock', 'jobs_pairs',
              'jobs_recheck'):
        copy(WORK / (f + '.txt'), 'settings/' + f + '.txt')
        copy(WORK / (f + '.log'), 'results/logs/' + f + '.log')
    out = W / 'out'
    for src in ('Levels.csv', 'Variant_minus_Baseline.csv', 'Policy_minus_SQ.csv', 'Annual.csv', 'Switch_Interaction.csv',
                'Shock_Effects_Annual.csv', 'Shock_Effects_Summary.csv', 'Shock_Interaction_Annual.csv',
                'Shock_Interaction_Summary.csv', 'Equation_Checks.csv', 'Checks_All_Runs.csv',
                'Expenditure_GDP_Check_All_Runs.csv'):
        copy(out / src, 'results/' + src)
    for folder, label in (('an', 'Integrated'), ('an_base', 'Baseline')):
        for src in ('Checks.csv', 'Summary.csv', 'Versus_SQ.csv'):
            copy(out / folder / src, 'results/Analyze_%s_%s' % (label, src))
    copy(W / 'chk_regression.txt', 'results/Regression.txt')
    copy(W / 'chk_recheck.txt', 'results/Recheck_Final_Code.txt')
    manifest = [dict(path=str(p.relative_to(DST)), size=p.stat().st_size, sha256=sha(p))
                for p in sorted(DST.rglob('*')) if p.is_file()]
    write_csv('Manifest_SHA256.csv', manifest)
    size = sum(p.stat().st_size for p in DST.rglob('*') if p.is_file())
    print('files', len(manifest) + 1, 'bytes', size, 'index rows', len(index), 'stored raw', len(stored_here),
          'largest', max(r['size'] for r in manifest), 'runs', len({r['run'] for r in index}), 'refs', len(refs))


main()
