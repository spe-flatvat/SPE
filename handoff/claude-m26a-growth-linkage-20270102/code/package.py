#!/usr/bin/env python3
"""package.py  -- assemble handoff/claude-m26a-growth-linkage-20270102/ inside the sparse clone (no overwrite)."""
import csv
import hashlib
import shutil
import subprocess
from pathlib import Path

W = Path('/dev/shm/m26')
REPO = W / 'repo'
NAME = 'handoff/claude-m26a-growth-linkage-20270102'
DST = REPO / NAME
CODE, DELIVER, WORK = Path('/home/claude/m26/code'), Path('/home/claude/m26/deliver'), Path('/home/claude/m26/work')
B37 = ('b37a1c501dbd2e2af0c27acedc6cfda52ad08c50', 'handoff/claude-m25f-housing-cash-cost-20270102/raw')
CNV = ('2d99a77534f311f0a64f007415d6da88bebdd168', 'handoff/claude-m25f-convergence-followup-20270102/raw')
CASES = ['%s_%s_%s' % (a, b, c) for a in ('DF', 'DFC') for b in ('M05', 'ZERO') for c in ('SQ', 'F', 'N3')]
SKIP = ('S_CRH_', 'S_OWNBCR0_', 'S_OWN0_', 'S_OWNB2_', 'AL7_')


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
    known, base = {}, []
    for case in CASES:
        for p in sorted((W / 'fixed' / ('X_' + case)).glob('*.csv')):
            digest = sha(p)
            for commit, root in (CNV, B37):
                q = REPO / root / case / p.name
                if q.exists() and sha(q) == digest:
                    break
            else:
                hits = [(c, r, c2.name) for c, r in (CNV, B37) for c2 in sorted((REPO / r).glob('*'))
                        if (c2 / p.name).exists() and sha(c2 / p.name) == digest]
                if not hits:
                    raise SystemExit('no fixed source for %s %s' % (case, p.name))
                commit, root = hits[0][:2]
                q = REPO / root / hits[0][2] / p.name
            ref = str(q.relative_to(REPO))
            base.append(dict(case=case, file=p.name, size=p.stat().st_size, sha256=digest, source_commit=commit, source_path=ref))
            known.setdefault(digest, ('', commit, ref))
    index = []
    runs = sorted(r for r in (W / 'runs').glob('X_*') if not r.name[2:].startswith(SKIP))
    # candidate and shock runs first, so that the OFF runs resolve to the fixed originals
    runs.sort(key=lambda r: r.name.startswith('X_OFF'))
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
    write_csv('results/Base_Reference.csv', base)
    for f in ('Report.md', 'Growth_Path_Matrix.md', 'Comparison.md', 'Issue_Register.md', 'Reproduce.md'):
        copy(DELIVER / f, f)
    for f in ('M26A.py', 'apply_m26a.py', 'decompose.py', 'shocks.py', 'compare.py', 'write_comparison.py', 'checks_all.py',
              'offcmp.py', 'batch26.sh', 'package.py'):
        copy(CODE / f, 'code/' + f)
    d = subprocess.run(['diff', '-ru', 'stage', 'stage_a'], cwd=W, capture_output=True, text=True)
    (DST / 'code/Stage_Diff.patch').write_text(d.stdout)
    for f in ('off.txt', 'shock.txt', 'fix.txt', 'shock3.txt', 'final.txt', 'last.txt'):
        copy(WORK / f, 'settings/' + f)
    for f in ('off.log', 'shock.log', 'fix.log', 'shock3.log', 'final.log', 'last.log'):
        copy(WORK / f, 'results/logs/' + f)
    out = W / 'out'
    for src, rel in (('Expansion_Decomposition.csv', 'Expansion_Decomposition.csv'),
                     ('Expansion_Decomposition_TargetAlpha.csv', 'Expansion_Decomposition_TargetAlpha.csv'),
                     ('Shock_Response_Annual.csv', 'Shock_Response_Annual.csv'),
                     ('Shock_Response_Summary.csv', 'Shock_Response_Summary.csv'),
                     ('Checks_All_Runs.csv', 'Checks_All_Runs.csv'),
                     ('base/Checks.csv', 'Checks_Base.csv'), ('base/Annual.csv', 'Annual_Base.csv'),
                     ('fix/Checks.csv', 'Checks_TargetAlpha.csv'), ('fix/Annual.csv', 'Annual_TargetAlpha.csv'),
                     ('cmp/Levels.csv', 'Levels.csv'), ('cmp/TargetAlpha_minus_Base.csv', 'TargetAlpha_minus_Base.csv'),
                     ('cmp/Policy_minus_SQ.csv', 'Policy_minus_SQ.csv'),
                     ('cmp/Policy_minus_SQ_Annual.csv', 'Policy_minus_SQ_Annual.csv')):
        copy(out / src, 'results/' + rel)
    copy(out / 'Regression.txt', 'results/Regression.txt')
    manifest = [dict(path=str(p.relative_to(DST)), size=p.stat().st_size, sha256=sha(p))
                for p in sorted(DST.rglob('*')) if p.is_file()]
    write_csv('Manifest_SHA256.csv', manifest)
    size = sum(p.stat().st_size for p in DST.rglob('*') if p.is_file())
    print('files', len(manifest) + 1, 'bytes', size, 'index rows', len(index), 'stored', sum(1 for r in index if r['stored_path'] and r['stored_path'].endswith(r['run'] + '/' + r['file'])), 'largest', max(r['size'] for r in manifest))


main()
